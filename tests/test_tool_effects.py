"""The served effect closure of the Atlassian connector.

Two rows of ``CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT`` are bound here:

- R007: every served configuration read serves a closed named output model,
  and the generated Api method narrows the upstream body to the model's
  allowlist, so a run-time-minted secret-like key in an upstream body never
  leaves the connector.
- R008: every write tool is explicitly declared destructive on its Api
  method, and every served tool's annotations match the fleet effect table
  below, which enumerates every served tool of the default deployment.

The effect table was measured over the served surface; a served surface that
drifts from the table fails these tests.
"""

from __future__ import annotations

import asyncio
import importlib
import inspect
import json
import os
import pkgutil
import re
import secrets
from typing import Any, get_args

import pytest
from pydantic import BaseModel
from scion_sdk.connector import build_server
from scion_sdk.mcp.destructive import is_declared_destructive
from scion_sdk.mcp.method_tools import operation_verb

PACKAGE = "atlassian_agent"

#: Every served tool and its fleet effect, measured over the served surface of
#: the default (cloud) deployment. A write is a name carrying a fleet write
#: token and no read-hint token; every other served name is a read.
EFFECT_TABLE: dict[str, str] = {
    "admin_cloud_add_resource_to_policy": "write",
    "admin_cloud_assign_role": "write",
    "admin_cloud_assign_role_to_group": "write",
    "admin_cloud_create_policy": "write",
    "admin_cloud_delete_policy": "write",
    "admin_cloud_delete_policy_resource": "write",
    "admin_cloud_delete_v1_orgs_org_id_directory_groups_group_id": "write",
    "admin_cloud_delete_v1_orgs_org_id_directory_groups_group_id_memberships_account_id": "write",
    "admin_cloud_delete_v1_orgs_org_id_directory_users_account_id": "write",
    "admin_cloud_delete_v2_orgs_org_id_directories_directory_id_groups_group_id": "write",
    "admin_cloud_delete_v2_orgs_org_id_directories_directory_id_groups_group_id_memberships_account_id": "write",
    "admin_cloud_delete_v2_orgs_org_id_directories_directory_id_users_account_id": "write",
    "admin_cloud_get_directories_for_org": "read",
    "admin_cloud_get_directory_user_details": "read",
    "admin_cloud_get_directory_users": "read",
    "admin_cloud_get_directory_users_count": "read",
    "admin_cloud_get_domain_by_id": "read",
    "admin_cloud_get_domains": "read",
    "admin_cloud_get_event_actions": "read",
    "admin_cloud_get_event_by_id": "read",
    "admin_cloud_get_events": "read",
    "admin_cloud_get_group": "read",
    "admin_cloud_get_group_role_assignments": "read",
    "admin_cloud_get_groups": "read",
    "admin_cloud_get_groups_count": "read",
    "admin_cloud_get_groups_stats": "read",
    "admin_cloud_get_org_by_id": "read",
    "admin_cloud_get_orgs": "read",
    "admin_cloud_get_policies": "read",
    "admin_cloud_get_policy_by_id": "read",
    "admin_cloud_get_user_role_assignments": "read",
    "admin_cloud_get_user_stats": "read",
    "admin_cloud_get_users": "read",
    "admin_cloud_get_v1_orgs_org_id_directory_users_account_id_last_active_dates": "read",
    "admin_cloud_poll_events": "read",
    "admin_cloud_post_v1_orgs_org_id_directory_groups": "write",
    "admin_cloud_post_v1_orgs_org_id_directory_groups_group_id_memberships": "write",
    "admin_cloud_post_v1_orgs_org_id_directory_users_account_id_restore_access": "write",
    "admin_cloud_post_v1_orgs_org_id_directory_users_account_id_suspend_access": "write",
    "admin_cloud_post_v1_orgs_org_id_users_invite": "write",
    "admin_cloud_post_v1_orgs_org_id_users_user_id_role_assignments_assign": "write",
    "admin_cloud_post_v1_orgs_org_id_users_user_id_role_assignments_revoke": "write",
    "admin_cloud_post_v2_orgs_org_id_directories_directory_id_groups": "write",
    "admin_cloud_post_v2_orgs_org_id_directories_directory_id_groups_group_id_memberships": "write",
    "admin_cloud_post_v2_orgs_org_id_directories_directory_id_groups_group_id_role_assignments_assign": "write",
    "admin_cloud_post_v2_orgs_org_id_directories_directory_id_groups_group_id_role_assignments_revoke": "write",
    "admin_cloud_post_v2_orgs_org_id_directories_directory_id_users_account_id_restore": "write",
    "admin_cloud_post_v2_orgs_org_id_directories_directory_id_users_account_id_suspend": "write",
    "admin_cloud_post_v2_orgs_org_id_users_invite": "write",
    "admin_cloud_query_workspaces_v2": "read",
    "admin_cloud_revoke_role": "write",
    "admin_cloud_revoke_role_to_group": "write",
    "admin_cloud_search_groups": "read",
    "admin_cloud_search_users": "read",
    "admin_cloud_update_policy": "write",
    "admin_cloud_update_policy_resource": "write",
    "admin_cloud_validate_policy": "read",
    "api_access_cloud_bulk_revoke_api_tokens": "write",
    "api_access_cloud_count_service_account_api_tokens": "read",
    "api_access_cloud_get_all_api_keys_by_org_id": "read",
    "api_access_cloud_get_all_api_tokens_by_org_id": "read",
    "api_access_cloud_get_api_key_count_by_org_id": "read",
    "api_access_cloud_get_api_token_count_by_org_id": "read",
    "api_access_cloud_get_service_account_api_token": "read",
    "api_access_cloud_revoke_api_key": "write",
    "api_access_cloud_revoke_api_tokens": "write",
    "atlassian_ingest_confluence": "read",
    "atlassian_ingest_issues": "read",
    "confluence_add_calendar_event": "write",
    "confluence_check_access_by_email": "read",
    "confluence_convert_content_ids_to_content_types": "read",
    "confluence_create_attachment_property": "write",
    "confluence_create_blog_post": "write",
    "confluence_create_blogpost_property": "write",
    "confluence_create_bulk_user_lookup": "read",
    "confluence_create_comment_property": "write",
    "confluence_create_custom_content": "write",
    "confluence_create_custom_content_property": "write",
    "confluence_create_database": "write",
    "confluence_create_database_property": "write",
    "confluence_create_folder": "write",
    "confluence_create_folder_property": "write",
    "confluence_create_footer_comment": "write",
    "confluence_create_inline_comment": "write",
    "confluence_create_page": "write",
    "confluence_create_page_property": "write",
    "confluence_create_smart_link": "write",
    "confluence_create_smart_link_property": "write",
    "confluence_create_space": "write",
    "confluence_create_space_property": "write",
    "confluence_create_space_role": "write",
    "confluence_create_whiteboard": "write",
    "confluence_create_whiteboard_property": "write",
    "confluence_delete_attachment": "write",
    "confluence_delete_attachment_property_by_id": "write",
    "confluence_delete_blog_post": "write",
    "confluence_delete_blogpost_property_by_id": "write",
    "confluence_delete_comment_property_by_id": "write",
    "confluence_delete_custom_content": "write",
    "confluence_delete_custom_content_property_by_id": "write",
    "confluence_delete_database": "write",
    "confluence_delete_database_property_by_id": "write",
    "confluence_delete_folder": "write",
    "confluence_delete_folder_property_by_id": "write",
    "confluence_delete_footer_comment": "write",
    "confluence_delete_forge_app_property": "write",
    "confluence_delete_inline_comment": "write",
    "confluence_delete_page": "write",
    "confluence_delete_page_property_by_id": "write",
    "confluence_delete_smart_link": "write",
    "confluence_delete_smart_link_property_by_id": "write",
    "confluence_delete_space_default_classification_level": "write",
    "confluence_delete_space_property_by_id": "write",
    "confluence_delete_space_role": "write",
    "confluence_delete_whiteboard": "write",
    "confluence_delete_whiteboard_property_by_id": "write",
    "confluence_disable_admin_key": "write",
    "confluence_enable_admin_key": "write",
    "confluence_get_admin_key": "read",
    "confluence_get_attachment_by_id": "read",
    "confluence_get_attachment_comments": "read",
    "confluence_get_attachment_content_properties": "read",
    "confluence_get_attachment_content_properties_by_id": "read",
    "confluence_get_attachment_labels": "read",
    "confluence_get_attachment_operations": "read",
    "confluence_get_attachment_version_details": "read",
    "confluence_get_attachment_versions": "read",
    "confluence_get_attachments": "read",
    "confluence_get_available_space_permissions": "read",
    "confluence_get_available_space_roles": "read",
    "confluence_get_blog_post_by_id": "write",
    "confluence_get_blog_post_classification_level": "write",
    "confluence_get_blog_post_footer_comments": "write",
    "confluence_get_blog_post_inline_comments": "write",
    "confluence_get_blog_post_labels": "write",
    "confluence_get_blog_post_like_count": "write",
    "confluence_get_blog_post_like_users": "write",
    "confluence_get_blog_post_operations": "write",
    "confluence_get_blog_post_version_details": "write",
    "confluence_get_blog_post_versions": "write",
    "confluence_get_blog_posts": "read",
    "confluence_get_blog_posts_in_space": "read",
    "confluence_get_blogpost_attachments": "read",
    "confluence_get_blogpost_content_properties": "read",
    "confluence_get_blogpost_content_properties_by_id": "read",
    "confluence_get_calendars": "read",
    "confluence_get_child_custom_content": "read",
    "confluence_get_child_pages": "read",
    "confluence_get_classification_levels": "read",
    "confluence_get_comment_content_properties": "read",
    "confluence_get_comment_content_properties_by_id": "read",
    "confluence_get_custom_content_attachments": "read",
    "confluence_get_custom_content_by_id": "read",
    "confluence_get_custom_content_by_type": "read",
    "confluence_get_custom_content_by_type_in_blog_post": "write",
    "confluence_get_custom_content_by_type_in_page": "read",
    "confluence_get_custom_content_by_type_in_space": "read",
    "confluence_get_custom_content_comments": "read",
    "confluence_get_custom_content_content_properties": "read",
    "confluence_get_custom_content_content_properties_by_id": "read",
    "confluence_get_custom_content_labels": "read",
    "confluence_get_custom_content_operations": "read",
    "confluence_get_custom_content_version_details": "read",
    "confluence_get_custom_content_versions": "read",
    "confluence_get_data_policy_metadata": "read",
    "confluence_get_data_policy_spaces": "read",
    "confluence_get_database_ancestors": "read",
    "confluence_get_database_by_id": "read",
    "confluence_get_database_classification_level": "read",
    "confluence_get_database_content_properties": "read",
    "confluence_get_database_content_properties_by_id": "read",
    "confluence_get_database_descendants": "read",
    "confluence_get_database_direct_children": "read",
    "confluence_get_database_operations": "read",
    "confluence_get_folder_ancestors": "read",
    "confluence_get_folder_by_id": "read",
    "confluence_get_folder_content_properties": "read",
    "confluence_get_folder_content_properties_by_id": "read",
    "confluence_get_folder_descendants": "read",
    "confluence_get_folder_direct_children": "read",
    "confluence_get_folder_operations": "read",
    "confluence_get_footer_comment_by_id": "read",
    "confluence_get_footer_comment_children": "read",
    "confluence_get_footer_comment_operations": "read",
    "confluence_get_footer_comment_version_details": "read",
    "confluence_get_footer_comment_versions": "read",
    "confluence_get_footer_comments": "read",
    "confluence_get_footer_like_count": "read",
    "confluence_get_footer_like_users": "read",
    "confluence_get_forge_app_properties": "read",
    "confluence_get_forge_app_property": "read",
    "confluence_get_inline_comment_by_id": "read",
    "confluence_get_inline_comment_children": "read",
    "confluence_get_inline_comment_operations": "read",
    "confluence_get_inline_comment_version_details": "read",
    "confluence_get_inline_comment_versions": "read",
    "confluence_get_inline_comments": "read",
    "confluence_get_inline_like_count": "read",
    "confluence_get_inline_like_users": "read",
    "confluence_get_label_attachments": "read",
    "confluence_get_label_blog_posts": "read",
    "confluence_get_label_pages": "read",
    "confluence_get_labels": "read",
    "confluence_get_page_ancestors": "read",
    "confluence_get_page_attachments": "read",
    "confluence_get_page_by_id": "read",
    "confluence_get_page_classification_level": "read",
    "confluence_get_page_content_properties": "read",
    "confluence_get_page_content_properties_by_id": "read",
    "confluence_get_page_descendants": "read",
    "confluence_get_page_direct_children": "read",
    "confluence_get_page_footer_comments": "read",
    "confluence_get_page_inline_comments": "read",
    "confluence_get_page_labels": "read",
    "confluence_get_page_like_count": "read",
    "confluence_get_page_like_users": "read",
    "confluence_get_page_operations": "read",
    "confluence_get_page_version_details": "read",
    "confluence_get_page_versions": "read",
    "confluence_get_pages": "read",
    "confluence_get_pages_in_space": "read",
    "confluence_get_smart_link_ancestors": "write",
    "confluence_get_smart_link_by_id": "write",
    "confluence_get_smart_link_content_properties": "write",
    "confluence_get_smart_link_content_properties_by_id": "write",
    "confluence_get_smart_link_descendants": "write",
    "confluence_get_smart_link_direct_children": "write",
    "confluence_get_smart_link_operations": "write",
    "confluence_get_space_by_id": "read",
    "confluence_get_space_content_labels": "read",
    "confluence_get_space_default_classification_level": "read",
    "confluence_get_space_labels": "read",
    "confluence_get_space_operations": "read",
    "confluence_get_space_permissions_assignments": "read",
    "confluence_get_space_properties": "read",
    "confluence_get_space_property_by_id": "read",
    "confluence_get_space_role_assignments": "read",
    "confluence_get_space_role_mode": "read",
    "confluence_get_space_roles_by_id": "read",
    "confluence_get_spaces": "read",
    "confluence_get_task_by_id": "read",
    "confluence_get_tasks": "read",
    "confluence_get_whiteboard_ancestors": "read",
    "confluence_get_whiteboard_by_id": "read",
    "confluence_get_whiteboard_classification_level": "read",
    "confluence_get_whiteboard_content_properties": "read",
    "confluence_get_whiteboard_content_properties_by_id": "read",
    "confluence_get_whiteboard_descendants": "read",
    "confluence_get_whiteboard_direct_children": "read",
    "confluence_get_whiteboard_operations": "read",
    "confluence_invite_by_email": "write",
    "confluence_post_blog_post_classification_level": "write",
    "confluence_post_database_classification_level": "write",
    "confluence_post_page_classification_level": "write",
    "confluence_post_redact_blog": "write",
    "confluence_post_redact_page": "write",
    "confluence_post_whiteboard_classification_level": "write",
    "confluence_put_blog_post_classification_level": "write",
    "confluence_put_database_classification_level": "write",
    "confluence_put_forge_app_property": "write",
    "confluence_put_page_classification_level": "write",
    "confluence_put_space_default_classification_level": "write",
    "confluence_put_whiteboard_classification_level": "write",
    "confluence_set_space_role_assignments": "write",
    "confluence_update_attachment_property_by_id": "write",
    "confluence_update_blog_post": "write",
    "confluence_update_blogpost_property_by_id": "write",
    "confluence_update_comment_property_by_id": "write",
    "confluence_update_custom_content": "write",
    "confluence_update_custom_content_property_by_id": "write",
    "confluence_update_database_property_by_id": "write",
    "confluence_update_folder_property_by_id": "write",
    "confluence_update_footer_comment": "write",
    "confluence_update_inline_comment": "write",
    "confluence_update_page": "write",
    "confluence_update_page_property_by_id": "write",
    "confluence_update_page_title": "write",
    "confluence_update_smart_link_property_by_id": "write",
    "confluence_update_space_property_by_id": "write",
    "confluence_update_space_role": "write",
    "confluence_update_task": "write",
    "confluence_update_whiteboard_property_by_id": "write",
    "control_cloud_ap_is_add_users_to_policy": "write",
    "control_cloud_ap_is_attach_detach_resources_v2": "read",
    "control_cloud_ap_is_bulk_fetch_auth_policy": "read",
    "control_cloud_ap_is_create_policy": "write",
    "control_cloud_ap_is_create_policy_v2": "write",
    "control_cloud_ap_is_create_resource": "write",
    "control_cloud_ap_is_delete_policy": "write",
    "control_cloud_ap_is_delete_resource": "write",
    "control_cloud_ap_is_delete_resources": "write",
    "control_cloud_ap_is_delete_resources_v2": "write",
    "control_cloud_ap_is_get_policies": "read",
    "control_cloud_ap_is_get_policies_v2": "read",
    "control_cloud_ap_is_get_policy": "read",
    "control_cloud_ap_is_get_policy_v2": "read",
    "control_cloud_ap_is_get_resources": "read",
    "control_cloud_ap_is_get_resources_v2": "read",
    "control_cloud_ap_is_get_task_status": "read",
    "control_cloud_ap_is_publish_draft_policies": "read",
    "control_cloud_ap_is_update_policy": "write",
    "control_cloud_ap_is_update_policy_v2": "write",
    "control_cloud_ap_is_update_resource": "write",
    "control_cloud_ap_is_validate_policy": "read",
    "dlp_cloud_archive_level": "write",
    "dlp_cloud_create_level": "write",
    "dlp_cloud_edit_level": "read",
    "dlp_cloud_get_level": "read",
    "dlp_cloud_get_level_list": "read",
    "dlp_cloud_publish_level": "read",
    "dlp_cloud_reorder": "read",
    "dlp_cloud_restore_level": "read",
    "jira_add_actor_users": "write",
    "jira_add_atlassian_team": "write",
    "jira_add_attachment": "write",
    "jira_add_comment": "write",
    "jira_add_field_to_default_screen": "write",
    "jira_add_gadget": "write",
    "jira_add_issue_types_to_context": "write",
    "jira_add_issue_types_to_issue_type_scheme": "write",
    "jira_add_notifications": "write",
    "jira_add_project_role_actors_to_role": "write",
    "jira_add_screen_tab": "write",
    "jira_add_screen_tab_field": "write",
    "jira_add_security_level": "write",
    "jira_add_security_level_members": "write",
    "jira_add_share_permission": "write",
    "jira_add_user_to_group": "write",
    "jira_add_vote": "write",
    "jira_add_watcher": "write",
    "jira_add_worklog": "write",
    "jira_addon_properties_resource_delete_addon_property_delete": "write",
    "jira_addon_properties_resource_get_addon_properties_get": "read",
    "jira_addon_properties_resource_get_addon_property_get": "read",
    "jira_addon_properties_resource_put_addon_property_put": "write",
    "jira_analyse_expression": "read",
    "jira_app_issue_field_value_update_resource_update_issue_fields_put": "write",
    "jira_append_mappings_for_issue_type_screen_scheme": "read",
    "jira_archive_issues": "write",
    "jira_archive_issues_async": "write",
    "jira_archive_plan": "write",
    "jira_archive_project": "write",
    "jira_assign_field_configuration_scheme_to_project": "write",
    "jira_assign_issue": "write",
    "jira_assign_issue_type_scheme_to_project": "write",
    "jira_assign_issue_type_screen_scheme_to_project": "write",
    "jira_assign_permission_scheme": "write",
    "jira_assign_projects_to_custom_field_context": "write",
    "jira_assign_scheme_to_project": "write",
    "jira_associate_projects_to_field_association_schemes": "read",
    "jira_associate_schemes_to_projects": "read",
    "jira_bulk_delete_issue_property": "write",
    "jira_bulk_delete_worklogs": "write",
    "jira_bulk_edit_dashboards": "read",
    "jira_bulk_fetch_issues": "read",
    "jira_bulk_get_groups": "read",
    "jira_bulk_get_users": "read",
    "jira_bulk_get_users_migration": "read",
    "jira_bulk_move_worklogs": "write",
    "jira_bulk_pin_unpin_projects_async": "read",
    "jira_bulk_set_issue_properties_by_issue": "write",
    "jira_bulk_set_issue_property": "write",
    "jira_bulk_set_issues_properties_list": "read",
    "jira_cancel_task": "write",
    "jira_change_filter_owner": "read",
    "jira_clone_field_association_scheme": "read",
    "jira_connect_to_forge_migration_fetch_task_resource_fetch_migration_task_get": "read",
    "jira_connect_to_forge_migration_task_submission_resource_submit_task_post": "write",
    "jira_copy_dashboard": "read",
    "jira_count_issues": "read",
    "jira_create_associations": "write",
    "jira_create_component": "write",
    "jira_create_custom_field": "write",
    "jira_create_custom_field_context": "write",
    "jira_create_custom_field_option": "write",
    "jira_create_dashboard": "write",
    "jira_create_field_association_scheme": "write",
    "jira_create_field_configuration": "write",
    "jira_create_field_configuration_scheme": "write",
    "jira_create_filter": "write",
    "jira_create_group": "write",
    "jira_create_issue": "write",
    "jira_create_issue_field_option": "write",
    "jira_create_issue_link_type": "write",
    "jira_create_issue_security_scheme": "write",
    "jira_create_issue_type": "write",
    "jira_create_issue_type_avatar": "write",
    "jira_create_issue_type_scheme": "write",
    "jira_create_issue_type_screen_scheme": "write",
    "jira_create_issues": "write",
    "jira_create_notification_scheme": "write",
    "jira_create_or_update_remote_issue_link": "write",
    "jira_create_permission_grant": "write",
    "jira_create_permission_scheme": "write",
    "jira_create_plan": "write",
    "jira_create_plan_only_team": "write",
    "jira_create_priority": "write",
    "jira_create_priority_scheme": "write",
    "jira_create_project": "write",
    "jira_create_project_avatar": "write",
    "jira_create_project_category": "write",
    "jira_create_project_role": "write",
    "jira_create_project_with_custom_template": "write",
    "jira_create_related_work": "write",
    "jira_create_resolution": "write",
    "jira_create_screen": "write",
    "jira_create_screen_scheme": "write",
    "jira_create_statuses": "write",
    "jira_create_ui_modification": "write",
    "jira_create_user": "write",
    "jira_create_version": "write",
    "jira_create_workflow": "write",
    "jira_create_workflow_scheme": "write",
    "jira_create_workflow_scheme_draft_from_parent": "write",
    "jira_create_workflow_transition_property": "write",
    "jira_create_workflows": "write",
    "jira_delete_actor": "write",
    "jira_delete_and_replace_version": "write",
    "jira_delete_avatar": "write",
    "jira_delete_comment": "write",
    "jira_delete_comment_property": "write",
    "jira_delete_component": "write",
    "jira_delete_custom_field": "write",
    "jira_delete_custom_field_context": "write",
    "jira_delete_custom_field_option": "write",
    "jira_delete_dashboard": "write",
    "jira_delete_dashboard_item_property": "write",
    "jira_delete_default_workflow": "write",
    "jira_delete_draft_default_workflow": "write",
    "jira_delete_draft_workflow_mapping": "write",
    "jira_delete_favourite_for_filter": "write",
    "jira_delete_field_association_scheme": "write",
    "jira_delete_field_configuration": "write",
    "jira_delete_field_configuration_scheme": "write",
    "jira_delete_filter": "write",
    "jira_delete_forge_app_property": "write",
    "jira_delete_inactive_workflow": "write",
    "jira_delete_issue": "write",
    "jira_delete_issue_field_option": "write",
    "jira_delete_issue_link": "write",
    "jira_delete_issue_link_type": "write",
    "jira_delete_issue_property": "write",
    "jira_delete_issue_type": "write",
    "jira_delete_issue_type_property": "write",
    "jira_delete_issue_type_scheme": "write",
    "jira_delete_issue_type_screen_scheme": "write",
    "jira_delete_notification_scheme": "write",
    "jira_delete_permission_scheme": "write",
    "jira_delete_permission_scheme_entity": "write",
    "jira_delete_plan_only_team": "write",
    "jira_delete_priority": "write",
    "jira_delete_priority_scheme": "write",
    "jira_delete_project": "write",
    "jira_delete_project_asynchronously": "write",
    "jira_delete_project_avatar": "write",
    "jira_delete_project_property": "write",
    "jira_delete_project_role": "write",
    "jira_delete_project_role_actors_from_role": "write",
    "jira_delete_related_work": "write",
    "jira_delete_remote_issue_link_by_global_id": "write",
    "jira_delete_remote_issue_link_by_id": "write",
    "jira_delete_resolution": "write",
    "jira_delete_screen": "write",
    "jira_delete_screen_scheme": "write",
    "jira_delete_screen_tab": "write",
    "jira_delete_security_scheme": "write",
    "jira_delete_share_permission": "write",
    "jira_delete_statuses_by_id": "write",
    "jira_delete_ui_modification": "write",
    "jira_delete_user_property": "write",
    "jira_delete_version": "write",
    "jira_delete_webhook_by_id": "write",
    "jira_delete_workflow_mapping": "write",
    "jira_delete_workflow_scheme": "write",
    "jira_delete_workflow_scheme_draft": "write",
    "jira_delete_workflow_scheme_draft_issue_type": "write",
    "jira_delete_workflow_scheme_issue_type": "write",
    "jira_delete_workflow_transition_property": "write",
    "jira_delete_workflow_transition_rule_configurations": "write",
    "jira_delete_worklog": "write",
    "jira_delete_worklog_property": "write",
    "jira_do_transition": "read",
    "jira_duplicate_plan": "read",
    "jira_dynamic_modules_resource_get_modules_get": "read",
    "jira_dynamic_modules_resource_register_modules_post": "write",
    "jira_dynamic_modules_resource_remove_modules_delete": "write",
    "jira_edit_issue": "read",
    "jira_edit_template": "read",
    "jira_evaluate_jira_expression": "read",
    "jira_evaluate_jsis_jira_expression": "read",
    "jira_expand_attachment_for_humans": "read",
    "jira_expand_attachment_for_machines": "read",
    "jira_export_archived_issues": "read",
    "jira_find_assignable_users": "read",
    "jira_find_bulk_assignable_users": "read",
    "jira_find_components_for_projects": "read",
    "jira_find_groups": "read",
    "jira_find_user_keys_by_query": "read",
    "jira_find_users": "read",
    "jira_find_users_and_groups": "read",
    "jira_find_users_by_query": "read",
    "jira_find_users_for_picker": "read",
    "jira_find_users_with_all_permissions": "read",
    "jira_find_users_with_browse_permission": "read",
    "jira_fully_update_project_role": "write",
    "jira_get_accessible_project_type_by_key": "read",
    "jira_get_advanced_settings": "read",
    "jira_get_all_accessible_project_types": "read",
    "jira_get_all_application_roles": "read",
    "jira_get_all_available_dashboard_gadgets": "read",
    "jira_get_all_dashboards": "read",
    "jira_get_all_field_configuration_schemes": "read",
    "jira_get_all_field_configurations": "read",
    "jira_get_all_gadgets": "read",
    "jira_get_all_issue_field_options": "read",
    "jira_get_all_issue_type_schemes": "read",
    "jira_get_all_labels": "read",
    "jira_get_all_permission_schemes": "read",
    "jira_get_all_permissions": "read",
    "jira_get_all_project_avatars": "read",
    "jira_get_all_project_categories": "read",
    "jira_get_all_project_roles": "read",
    "jira_get_all_project_types": "read",
    "jira_get_all_projects": "read",
    "jira_get_all_screen_tab_fields": "read",
    "jira_get_all_screen_tabs": "read",
    "jira_get_all_statuses": "read",
    "jira_get_all_system_avatars": "read",
    "jira_get_all_user_data_classification_levels": "read",
    "jira_get_all_users": "read",
    "jira_get_all_users_default": "read",
    "jira_get_all_workflow_schemes": "read",
    "jira_get_all_workflows": "read",
    "jira_get_alternative_issue_types": "read",
    "jira_get_application_property": "read",
    "jira_get_application_role": "read",
    "jira_get_approximate_application_license_count": "read",
    "jira_get_approximate_license_count": "read",
    "jira_get_assigned_permission_scheme": "read",
    "jira_get_atlassian_team": "read",
    "jira_get_attachment": "read",
    "jira_get_attachment_content": "read",
    "jira_get_attachment_meta": "read",
    "jira_get_attachment_thumbnail": "read",
    "jira_get_audit_records": "read",
    "jira_get_auto_complete": "read",
    "jira_get_auto_complete_post": "write",
    "jira_get_available_priorities_by_priority_scheme": "read",
    "jira_get_available_screen_fields": "read",
    "jira_get_available_time_tracking_implementations": "read",
    "jira_get_available_transitions": "read",
    "jira_get_avatar_image_by_id": "read",
    "jira_get_avatar_image_by_owner": "read",
    "jira_get_avatar_image_by_type": "read",
    "jira_get_avatars": "read",
    "jira_get_banner": "read",
    "jira_get_bulk_changelogs": "read",
    "jira_get_bulk_editable_fields": "read",
    "jira_get_bulk_operation_progress": "read",
    "jira_get_bulk_permissions": "read",
    "jira_get_bulk_screen_tabs": "read",
    "jira_get_change_logs": "read",
    "jira_get_change_logs_by_ids": "read",
    "jira_get_columns": "read",
    "jira_get_comment": "read",
    "jira_get_comment_property": "read",
    "jira_get_comment_property_keys": "read",
    "jira_get_comments": "read",
    "jira_get_comments_by_ids": "read",
    "jira_get_component": "read",
    "jira_get_component_related_issues": "read",
    "jira_get_configuration": "read",
    "jira_get_contexts_for_field": "read",
    "jira_get_contexts_for_field_deprecated": "read",
    "jira_get_create_issue_meta": "write",
    "jira_get_create_issue_meta_issue_type_id": "write",
    "jira_get_create_issue_meta_issue_types": "write",
    "jira_get_current_user": "read",
    "jira_get_custom_field_configuration": "read",
    "jira_get_custom_field_contexts_for_projects_and_issue_types": "read",
    "jira_get_custom_field_option": "read",
    "jira_get_custom_fields_configurations": "read",
    "jira_get_dashboard": "read",
    "jira_get_dashboard_item_property": "read",
    "jira_get_dashboard_item_property_keys": "read",
    "jira_get_dashboards_paginated": "read",
    "jira_get_default_editor": "read",
    "jira_get_default_project_classification": "read",
    "jira_get_default_share_scope": "read",
    "jira_get_default_values": "read",
    "jira_get_default_workflow": "read",
    "jira_get_draft_default_workflow": "read",
    "jira_get_draft_workflow": "read",
    "jira_get_dynamic_webhooks_for_app": "read",
    "jira_get_edit_issue_meta": "read",
    "jira_get_events": "read",
    "jira_get_failed_webhooks": "read",
    "jira_get_favourite_filters": "read",
    "jira_get_features_for_project": "read",
    "jira_get_field_association_scheme_by_id": "read",
    "jira_get_field_association_scheme_item_parameters": "read",
    "jira_get_field_association_schemes": "read",
    "jira_get_field_auto_complete_for_query_string": "read",
    "jira_get_field_configuration_items": "read",
    "jira_get_field_configuration_scheme_mappings": "read",
    "jira_get_field_configuration_scheme_project_mapping": "read",
    "jira_get_field_project_associations": "read",
    "jira_get_fields": "read",
    "jira_get_fields_paginated": "read",
    "jira_get_filter": "read",
    "jira_get_filters_paginated": "read",
    "jira_get_forge_app_property": "read",
    "jira_get_forge_app_property_keys": "read",
    "jira_get_group": "read",
    "jira_get_hierarchy": "read",
    "jira_get_ids_of_worklogs_deleted_since": "read",
    "jira_get_ids_of_worklogs_modified_since": "read",
    "jira_get_is_watching_issue_bulk": "read",
    "jira_get_issue": "read",
    "jira_get_issue_all_types": "read",
    "jira_get_issue_field_option": "read",
    "jira_get_issue_limit_report": "read",
    "jira_get_issue_link": "write",
    "jira_get_issue_link_type": "write",
    "jira_get_issue_link_types": "write",
    "jira_get_issue_navigator_default_columns": "read",
    "jira_get_issue_picker_resource": "read",
    "jira_get_issue_property": "read",
    "jira_get_issue_property_keys": "read",
    "jira_get_issue_security_level": "read",
    "jira_get_issue_security_level_members": "read",
    "jira_get_issue_security_scheme": "read",
    "jira_get_issue_security_schemes": "read",
    "jira_get_issue_type": "read",
    "jira_get_issue_type_mappings_for_contexts": "read",
    "jira_get_issue_type_property": "read",
    "jira_get_issue_type_property_keys": "read",
    "jira_get_issue_type_scheme_for_projects": "read",
    "jira_get_issue_type_schemes_mapping": "read",
    "jira_get_issue_type_screen_scheme_mappings": "read",
    "jira_get_issue_type_screen_scheme_project_associations": "read",
    "jira_get_issue_type_screen_schemes": "read",
    "jira_get_issue_types_for_project": "read",
    "jira_get_issue_watchers": "read",
    "jira_get_issue_worklog": "read",
    "jira_get_license": "read",
    "jira_get_locale": "read",
    "jira_get_my_filters": "read",
    "jira_get_my_permissions": "read",
    "jira_get_notification_scheme": "read",
    "jira_get_notification_scheme_for_project": "read",
    "jira_get_notification_scheme_to_project_mappings": "read",
    "jira_get_notification_schemes": "read",
    "jira_get_options_for_context": "read",
    "jira_get_permission_scheme": "read",
    "jira_get_permission_scheme_grant": "write",
    "jira_get_permission_scheme_grants": "read",
    "jira_get_permitted_projects": "read",
    "jira_get_plan": "read",
    "jira_get_plan_only_team": "read",
    "jira_get_plans": "read",
    "jira_get_policies": "read",
    "jira_get_policy": "read",
    "jira_get_precomputations": "read",
    "jira_get_precomputations_by_id": "read",
    "jira_get_preference": "read",
    "jira_get_priorities": "read",
    "jira_get_priorities_by_priority_scheme": "read",
    "jira_get_priority": "read",
    "jira_get_priority_schemes": "read",
    "jira_get_project": "read",
    "jira_get_project_category_by_id": "read",
    "jira_get_project_classification_config": "read",
    "jira_get_project_components": "read",
    "jira_get_project_components_paginated": "read",
    "jira_get_project_context_mapping": "read",
    "jira_get_project_email": "read",
    "jira_get_project_fields": "read",
    "jira_get_project_issue_security_scheme": "read",
    "jira_get_project_issue_type_usages_for_status": "read",
    "jira_get_project_property": "read",
    "jira_get_project_property_keys": "read",
    "jira_get_project_role": "read",
    "jira_get_project_role_actors_for_role": "read",
    "jira_get_project_role_by_id": "read",
    "jira_get_project_role_details": "read",
    "jira_get_project_roles": "read",
    "jira_get_project_type_by_key": "read",
    "jira_get_project_usages_for_status": "read",
    "jira_get_project_usages_for_workflow": "read",
    "jira_get_project_usages_for_workflow_scheme": "read",
    "jira_get_project_versions": "read",
    "jira_get_project_versions_paginated": "read",
    "jira_get_projects_by_priority_scheme": "read",
    "jira_get_projects_for_issue_type_screen_scheme": "read",
    "jira_get_projects_with_field_schemes": "read",
    "jira_get_recent": "read",
    "jira_get_redaction_status": "read",
    "jira_get_related_work": "read",
    "jira_get_remote_issue_link_by_id": "write",
    "jira_get_remote_issue_links": "read",
    "jira_get_required_workflow_scheme_mappings": "read",
    "jira_get_resolution": "read",
    "jira_get_resolutions": "read",
    "jira_get_screen_schemes": "read",
    "jira_get_screens": "read",
    "jira_get_screens_for_field": "read",
    "jira_get_security_level_members": "read",
    "jira_get_security_levels": "read",
    "jira_get_security_levels_for_project": "read",
    "jira_get_selectable_issue_field_options": "read",
    "jira_get_selected_time_tracking_implementation": "read",
    "jira_get_server_info": "read",
    "jira_get_share_permission": "read",
    "jira_get_share_permissions": "read",
    "jira_get_shared_time_tracking_configuration": "read",
    "jira_get_status": "read",
    "jira_get_status_categories": "read",
    "jira_get_status_category": "read",
    "jira_get_statuses": "read",
    "jira_get_statuses_by_id": "read",
    "jira_get_statuses_by_name": "read",
    "jira_get_task": "read",
    "jira_get_teams": "read",
    "jira_get_transitions": "read",
    "jira_get_trashed_fields_paginated": "read",
    "jira_get_ui_modifications": "read",
    "jira_get_user": "read",
    "jira_get_user_default_columns": "read",
    "jira_get_user_email": "read",
    "jira_get_user_email_bulk": "read",
    "jira_get_user_groups": "read",
    "jira_get_user_property": "read",
    "jira_get_user_property_keys": "read",
    "jira_get_users_from_group": "read",
    "jira_get_valid_project_key": "read",
    "jira_get_valid_project_name": "read",
    "jira_get_version": "read",
    "jira_get_version_related_issues": "read",
    "jira_get_version_unresolved_issues": "read",
    "jira_get_visible_issue_field_options": "read",
    "jira_get_votes": "read",
    "jira_get_workflow": "read",
    "jira_get_workflow_project_issue_type_usages": "read",
    "jira_get_workflow_scheme": "read",
    "jira_get_workflow_scheme_draft": "read",
    "jira_get_workflow_scheme_draft_issue_type": "read",
    "jira_get_workflow_scheme_issue_type": "read",
    "jira_get_workflow_scheme_project_associations": "read",
    "jira_get_workflow_scheme_usages_for_workflow": "read",
    "jira_get_workflow_transition_properties": "read",
    "jira_get_workflow_transition_rule_configurations": "read",
    "jira_get_workflow_usages_for_status": "read",
    "jira_get_workflows_paginated": "read",
    "jira_get_worklog": "read",
    "jira_get_worklog_property": "read",
    "jira_get_worklog_property_keys": "read",
    "jira_get_worklogs_by_issue_id_and_worklog_id": "read",
    "jira_get_worklogs_for_ids": "read",
    "jira_link_issues": "write",
    "jira_list_workflow_history": "read",
    "jira_live_template": "read",
    "jira_match_issues": "read",
    "jira_merge_versions": "write",
    "jira_migrate_queries": "read",
    "jira_migration_resource_update_entity_properties_value_put": "write",
    "jira_migration_resource_workflow_rule_search_post": "write",
    "jira_move_priorities": "write",
    "jira_move_resolutions": "write",
    "jira_move_screen_tab": "write",
    "jira_move_screen_tab_field": "write",
    "jira_move_version": "write",
    "jira_notify": "read",
    "jira_parse_jql_queries": "read",
    "jira_partial_update_project_role": "write",
    "jira_publish_draft_workflow_scheme": "read",
    "jira_put_forge_app_property": "write",
    "jira_read_workflow_from_history": "read",
    "jira_read_workflow_previews": "read",
    "jira_read_workflow_schemes": "read",
    "jira_read_workflows": "read",
    "jira_redact": "read",
    "jira_refresh_webhooks": "read",
    "jira_register_dynamic_webhooks": "read",
    "jira_remove_associations": "write",
    "jira_remove_atlassian_team": "write",
    "jira_remove_attachment": "write",
    "jira_remove_custom_field_context_from_projects": "write",
    "jira_remove_default_project_classification": "write",
    "jira_remove_field_association_scheme_item_parameters": "write",
    "jira_remove_fields_associated_with_schemes": "write",
    "jira_remove_gadget": "write",
    "jira_remove_group": "write",
    "jira_remove_issue_type_from_issue_type_scheme": "write",
    "jira_remove_issue_types_from_context": "write",
    "jira_remove_issue_types_from_global_field_configuration_scheme": "write",
    "jira_remove_level": "write",
    "jira_remove_mappings_from_issue_type_screen_scheme": "write",
    "jira_remove_member_from_security_level": "write",
    "jira_remove_notification_from_notification_scheme": "write",
    "jira_remove_preference": "write",
    "jira_remove_project_category": "write",
    "jira_remove_screen_tab_field": "write",
    "jira_remove_template": "write",
    "jira_remove_user": "write",
    "jira_remove_user_from_group": "write",
    "jira_remove_vote": "write",
    "jira_remove_watcher": "write",
    "jira_rename_screen_tab": "write",
    "jira_reorder_custom_field_options": "read",
    "jira_reorder_issue_types_in_issue_type_scheme": "read",
    "jira_replace_custom_field_option": "read",
    "jira_replace_issue_field_option": "read",
    "jira_reset_columns": "write",
    "jira_reset_user_columns": "write",
    "jira_restore": "read",
    "jira_restore_custom_field": "read",
    "jira_sanitise_jql_queries": "read",
    "jira_save_template": "read",
    "jira_search": "read",
    "jira_search_and_reconsile_issues_using_jql": "read",
    "jira_search_and_reconsile_issues_using_jql_post": "write",
    "jira_search_field_association_scheme_fields": "read",
    "jira_search_field_association_scheme_projects": "read",
    "jira_search_for_issues_using_jql": "read",
    "jira_search_for_issues_using_jql_post": "write",
    "jira_search_priorities": "read",
    "jira_search_projects": "read",
    "jira_search_projects_using_security_schemes": "read",
    "jira_search_resolutions": "read",
    "jira_search_security_schemes": "read",
    "jira_search_workflows": "read",
    "jira_select_time_tracking_implementation": "read",
    "jira_service_registry_resource_services_get": "read",
    "jira_set_actors": "write",
    "jira_set_application_property": "write",
    "jira_set_banner": "write",
    "jira_set_columns": "write",
    "jira_set_comment_property": "write",
    "jira_set_dashboard_item_property": "write",
    "jira_set_default_levels": "write",
    "jira_set_default_priority": "write",
    "jira_set_default_resolution": "write",
    "jira_set_default_share_scope": "write",
    "jira_set_default_values": "write",
    "jira_set_favourite_for_filter": "write",
    "jira_set_field_configuration_scheme_mapping": "write",
    "jira_set_issue_navigator_default_columns": "write",
    "jira_set_issue_property": "write",
    "jira_set_issue_type_property": "write",
    "jira_set_locale": "write",
    "jira_set_preference": "write",
    "jira_set_project_property": "write",
    "jira_set_shared_time_tracking_configuration": "write",
    "jira_set_user_columns": "write",
    "jira_set_user_property": "write",
    "jira_set_workflow_scheme_draft_issue_type": "write",
    "jira_set_workflow_scheme_issue_type": "write",
    "jira_set_worklog_property": "write",
    "jira_store_avatar": "read",
    "jira_submit_bulk_delete": "write",
    "jira_submit_bulk_edit": "read",
    "jira_submit_bulk_move": "write",
    "jira_submit_bulk_transition": "read",
    "jira_submit_bulk_unwatch": "read",
    "jira_submit_bulk_watch": "read",
    "jira_suggested_priorities_for_mappings": "read",
    "jira_switch_workflow_scheme_for_project": "read",
    "jira_toggle_feature_for_project": "read",
    "jira_trash_custom_field": "read",
    "jira_trash_plan": "read",
    "jira_unarchive_issues": "write",
    "jira_update_atlassian_team": "write",
    "jira_update_comment": "write",
    "jira_update_component": "write",
    "jira_update_custom_field": "write",
    "jira_update_custom_field_configuration": "write",
    "jira_update_custom_field_context": "write",
    "jira_update_custom_field_option": "write",
    "jira_update_custom_field_value": "write",
    "jira_update_dashboard": "write",
    "jira_update_default_project_classification": "write",
    "jira_update_default_screen_scheme": "write",
    "jira_update_default_workflow": "write",
    "jira_update_draft_default_workflow": "write",
    "jira_update_draft_workflow_mapping": "write",
    "jira_update_field_association_scheme": "write",
    "jira_update_field_association_scheme_item_parameters": "write",
    "jira_update_field_configuration": "write",
    "jira_update_field_configuration_items": "write",
    "jira_update_field_configuration_scheme": "write",
    "jira_update_fields_associated_with_schemes": "write",
    "jira_update_filter": "write",
    "jira_update_gadget": "write",
    "jira_update_issue_field_option": "write",
    "jira_update_issue_link_type": "write",
    "jira_update_issue_security_scheme": "write",
    "jira_update_issue_type": "write",
    "jira_update_issue_type_scheme": "write",
    "jira_update_issue_type_screen_scheme": "write",
    "jira_update_multiple_custom_field_values": "write",
    "jira_update_notification_scheme": "write",
    "jira_update_permission_scheme": "write",
    "jira_update_plan": "write",
    "jira_update_plan_only_team": "write",
    "jira_update_precomputations": "write",
    "jira_update_priority": "write",
    "jira_update_priority_scheme": "write",
    "jira_update_project": "write",
    "jira_update_project_avatar": "write",
    "jira_update_project_category": "write",
    "jira_update_project_email": "write",
    "jira_update_related_work": "write",
    "jira_update_remote_issue_link": "write",
    "jira_update_resolution": "write",
    "jira_update_schemes": "write",
    "jira_update_screen": "write",
    "jira_update_screen_scheme": "write",
    "jira_update_security_level": "write",
    "jira_update_statuses": "write",
    "jira_update_ui_modification": "write",
    "jira_update_version": "write",
    "jira_update_workflow_mapping": "write",
    "jira_update_workflow_scheme": "write",
    "jira_update_workflow_scheme_draft": "write",
    "jira_update_workflow_transition_property": "write",
    "jira_update_workflow_transition_rule_configurations": "write",
    "jira_update_workflows": "write",
    "jira_update_worklog": "write",
    "jira_validate_create_workflows": "write",
    "jira_validate_project_key": "read",
    "jira_validate_update_workflows": "write",
    "jira_workflow_capabilities": "read",
    "org_cloud_add_resource_to_policy": "write",
    "org_cloud_assign_role": "write",
    "org_cloud_assign_role_to_group": "write",
    "org_cloud_create_policy": "write",
    "org_cloud_delete_policy": "write",
    "org_cloud_delete_policy_resource": "write",
    "org_cloud_delete_v1_orgs_org_id_directory_groups_group_id": "write",
    "org_cloud_delete_v1_orgs_org_id_directory_groups_group_id_memberships_account_id": "write",
    "org_cloud_delete_v1_orgs_org_id_directory_users_account_id": "write",
    "org_cloud_delete_v2_orgs_org_id_directories_directory_id_groups_group_id": "write",
    "org_cloud_delete_v2_orgs_org_id_directories_directory_id_groups_group_id_memberships_account_id": "write",
    "org_cloud_delete_v2_orgs_org_id_directories_directory_id_users_account_id": "write",
    "org_cloud_get_directories_for_org": "read",
    "org_cloud_get_directory_user_details": "read",
    "org_cloud_get_directory_users": "read",
    "org_cloud_get_directory_users_count": "read",
    "org_cloud_get_domain_by_id": "read",
    "org_cloud_get_domains": "read",
    "org_cloud_get_event_actions": "read",
    "org_cloud_get_event_by_id": "read",
    "org_cloud_get_events": "read",
    "org_cloud_get_group": "read",
    "org_cloud_get_group_role_assignments": "read",
    "org_cloud_get_groups": "read",
    "org_cloud_get_groups_count": "read",
    "org_cloud_get_groups_stats": "read",
    "org_cloud_get_org_by_id": "read",
    "org_cloud_get_orgs": "read",
    "org_cloud_get_policies": "read",
    "org_cloud_get_policy_by_id": "read",
    "org_cloud_get_user_role_assignments": "read",
    "org_cloud_get_user_stats": "read",
    "org_cloud_get_users": "read",
    "org_cloud_get_v1_orgs_org_id_directory_users_account_id_last_active_dates": "read",
    "org_cloud_poll_events": "read",
    "org_cloud_post_v1_orgs_org_id_directory_groups": "write",
    "org_cloud_post_v1_orgs_org_id_directory_groups_group_id_memberships": "write",
    "org_cloud_post_v1_orgs_org_id_directory_users_account_id_restore_access": "write",
    "org_cloud_post_v1_orgs_org_id_directory_users_account_id_suspend_access": "write",
    "org_cloud_post_v1_orgs_org_id_users_invite": "write",
    "org_cloud_post_v1_orgs_org_id_users_user_id_role_assignments_assign": "write",
    "org_cloud_post_v1_orgs_org_id_users_user_id_role_assignments_revoke": "write",
    "org_cloud_post_v2_orgs_org_id_directories_directory_id_groups": "write",
    "org_cloud_post_v2_orgs_org_id_directories_directory_id_groups_group_id_memberships": "write",
    "org_cloud_post_v2_orgs_org_id_directories_directory_id_groups_group_id_role_assignments_assign": "write",
    "org_cloud_post_v2_orgs_org_id_directories_directory_id_groups_group_id_role_assignments_revoke": "write",
    "org_cloud_post_v2_orgs_org_id_directories_directory_id_users_account_id_restore": "write",
    "org_cloud_post_v2_orgs_org_id_directories_directory_id_users_account_id_suspend": "write",
    "org_cloud_post_v2_orgs_org_id_users_invite": "write",
    "org_cloud_query_workspaces_v2": "read",
    "org_cloud_revoke_role": "write",
    "org_cloud_revoke_role_to_group": "write",
    "org_cloud_search_groups": "read",
    "org_cloud_search_users": "read",
    "org_cloud_update_policy": "write",
    "org_cloud_update_policy_resource": "write",
    "org_cloud_validate_policy": "read",
    "user_mgmt_cloud_delete_users_account_id_manage_api_tokens_token_id": "write",
    "user_mgmt_cloud_get_users_account_id_manage": "read",
    "user_mgmt_cloud_get_users_account_id_manage_api_tokens": "read",
    "user_mgmt_cloud_get_users_account_id_manage_profile": "read",
    "user_mgmt_cloud_patch_users_account_id_manage_profile": "write",
    "user_mgmt_cloud_post_users_account_id_manage_lifecycle_cancel_delete": "write",
    "user_mgmt_cloud_post_users_account_id_manage_lifecycle_delete": "write",
    "user_mgmt_cloud_post_users_account_id_manage_lifecycle_disable": "write",
    "user_mgmt_cloud_post_users_account_id_manage_lifecycle_enable": "write",
    "user_mgmt_cloud_put_users_account_id_manage_email": "write",
    "user_provisioning_cloud_create_a_group_in_active_directory": "write",
    "user_provisioning_cloud_create_a_user_in_an_active_directory": "write",
    "user_provisioning_cloud_delete_a_group": "write",
    "user_provisioning_cloud_delete_a_user_from_an_active_directory": "write",
    "user_provisioning_cloud_delete_admin_user_provisioning_v1_org_org_id_user_aaid_only_delete_user_in_db": "write",
    "user_provisioning_cloud_get": "read",
    "user_provisioning_cloud_get_a_user_from_active_directory": "read",
    "user_provisioning_cloud_get_all_groups_from_an_active_directory": "read",
    "user_provisioning_cloud_get_config": "read",
    "user_provisioning_cloud_get_extension_user_schemas": "read",
    "user_provisioning_cloud_get_group_resource_type": "read",
    "user_provisioning_cloud_get_group_schemas": "read",
    "user_provisioning_cloud_get_resource_types": "read",
    "user_provisioning_cloud_get_schemas": "read",
    "user_provisioning_cloud_get_scim_links": "read",
    "user_provisioning_cloud_get_scim_links_by_email": "read",
    "user_provisioning_cloud_get_user_resource_type": "read",
    "user_provisioning_cloud_get_user_schemas": "read",
    "user_provisioning_cloud_get_users_from_an_active_directory": "read",
    "user_provisioning_cloud_patch": "write",
    "user_provisioning_cloud_patch_user_information_in_an_active_directory": "write",
    "user_provisioning_cloud_put": "write",
    "user_provisioning_cloud_unlink_scim_user": "write",
    "user_provisioning_cloud_update_user_information_in_an_active_directory": "write",
}
_PAGE_FIELDS = frozenset(
    {"isLast", "maxResults", "nextPage", "self", "startAt", "total", "values"}
)

#: The served configuration reads and the closed top-level field sets of their
#: ``data`` models, documented from the upstream APIs: the Jira platform v3
#: API, the Jira Data Center agile 1.0 API and the SCIM 2.0 service-provider
#: config of RFC 7644. A served data model that drifts from these sets fails.
CONFIG_READS: dict[str, frozenset[str]] = {
    "jira_associate_projects_to_field_association_schemes": frozenset({"results"}),
    "jira_associate_schemes_to_projects": frozenset(
        {
            "description",
            "elapsedRuntime",
            "finished",
            "id",
            "lastUpdate",
            "message",
            "progress",
            "result",
            "self",
            "started",
            "status",
            "submitted",
            "submittedBy",
        }
    ),
    "jira_clone_field_association_scheme": frozenset(
        {"description", "id", "links", "name"}
    ),
    "jira_get_all_field_configuration_schemes": _PAGE_FIELDS,
    "jira_get_all_field_configurations": _PAGE_FIELDS,
    "jira_get_configuration": frozenset(
        {
            "attachmentsEnabled",
            "issueLinkingEnabled",
            "subTasksEnabled",
            "timeTrackingConfiguration",
            "timeTrackingEnabled",
            "unassignedIssuesAllowed",
            "votingEnabled",
            "watchingEnabled",
            "columnConfig",
            "estimation",
            "filter",
            "id",
            "name",
            "ranking",
            "self",
            "subQuery",
            "type",
        }
    ),
    "jira_get_custom_field_configuration": _PAGE_FIELDS,
    "jira_get_custom_fields_configurations": _PAGE_FIELDS,
    "jira_get_field_association_scheme_by_id": frozenset(
        {"description", "fieldsCount", "id", "isDefault", "links", "name"}
    ),
    "jira_get_field_association_scheme_item_parameters": frozenset(
        {"fieldId", "parameters", "workTypeParameters"}
    ),
    "jira_get_field_association_schemes": _PAGE_FIELDS,
    "jira_get_field_configuration_items": _PAGE_FIELDS,
    "jira_get_field_configuration_scheme_mappings": _PAGE_FIELDS,
    "jira_get_field_configuration_scheme_project_mapping": _PAGE_FIELDS,
    "jira_get_field_project_associations": _PAGE_FIELDS,
    "jira_get_issue_type_screen_scheme_project_associations": _PAGE_FIELDS,
    "jira_get_project_classification_config": frozenset(
        {
            "classificationLevels",
            "containerOverride",
            "defaultClassificationLevel",
            "organizationClassificationLevel",
        }
    ),
    "jira_get_shared_time_tracking_configuration": frozenset(
        {"defaultUnit", "timeFormat", "workingDaysPerWeek", "workingHoursPerDay"}
    ),
    "jira_get_workflow_scheme_project_associations": frozenset({"values"}),
    "jira_get_workflow_transition_rule_configurations": _PAGE_FIELDS,
    "jira_search_field_association_scheme_fields": _PAGE_FIELDS,
    "jira_search_field_association_scheme_projects": _PAGE_FIELDS,
    "user_provisioning_cloud_get_config": frozenset(
        {
            "authenticationSchemes",
            "bulk",
            "changePassword",
            "documentationUri",
            "etag",
            "filter",
            "meta",
            "patch",
            "schemas",
            "sort",
        }
    ),
}

#: A secret-shaped field name: a model may carry one only under a nested
#: feature model, never under a raw value type (see the guard below).
SECRET_SHAPED = re.compile(
    r"token|secret|password|api_key|apikey|credential|session|private_key",
    re.IGNORECASE,
)


def _api_methods() -> dict[str, Any]:
    """Every public method the generated Api clients define, keyed by name."""
    import atlassian_agent.api as api_package

    methods: dict[str, Any] = {}
    for info in pkgutil.iter_modules(api_package.__path__):
        module = importlib.import_module(f"atlassian_agent.api.{info.name}")
        for _class_name, cls in inspect.getmembers(module, inspect.isclass):
            if cls.__module__ != module.__name__:
                continue
            for method_name, member in vars(cls).items():
                if callable(member) and not method_name.startswith("_"):
                    methods.setdefault(method_name, member)
    return methods


@pytest.fixture(scope="module")
def served() -> dict[str, Any]:
    """The canonical served surface of the default deployment, built once."""
    for name in ("ATLASSIAN_JIRA_DEPLOYMENT", "ATLASSIAN_CONFLUENCE_DEPLOYMENT"):
        os.environ.pop(name, None)
    _, mcp = build_server(
        PACKAGE, command_args=["--transport", "stdio", "--auth-type", "none"]
    )

    async def listed() -> dict[str, Any]:
        return {tool.name: tool for tool in await mcp.list_tools()}

    return asyncio.run(listed())


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008
def test_every_served_tool_matches_the_effect_table(served: dict[str, Any]) -> None:
    """Every served tool's annotations equal the fleet effect table."""
    assert set(served) == set(EFFECT_TABLE), "the served surface drifted from the table"
    for name, tool in sorted(served.items()):
        annotations = tool.annotations
        assert annotations is not None, f"{name}: no declared effect"
        if EFFECT_TABLE[name] == "write":
            assert annotations.destructive_hint is True, (
                f"{name}: a write must be served destructive"
            )
            assert annotations.read_only_hint is False, (
                f"{name}: a write is not served read-only"
            )
        else:
            assert annotations.read_only_hint is True, (
                f"{name}: a read must be served read-only"
            )
            assert annotations.destructive_hint is not True, (
                f"{name}: a read is not served destructive"
            )


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008
def test_every_write_verb_api_method_carries_the_explicit_declaration() -> None:
    """The verb-keyed import-time loop declares every write-verb Api method."""
    methods = _api_methods()
    write_verbs = {"POST", "PUT", "PATCH", "DELETE"}
    writes = sorted(
        name
        for name, method in methods.items()
        if operation_verb(method) in write_verbs
    )
    assert writes, "no write-verb Api method found"
    undeclared = [name for name in writes if not is_declared_destructive(methods[name])]
    assert undeclared == [], f"undeclared write-verb methods: {undeclared}"


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008
def test_every_served_write_finds_its_declared_api_method(
    served: dict[str, Any],
) -> None:
    """Every served write whose Api method resolves carries the declaration."""
    methods = _api_methods()
    for name in sorted(served):
        if EFFECT_TABLE[name] != "write":
            continue
        method_name = next(
            (mn for mn in methods if name.endswith("_" + mn) or name == mn), None
        )
        if method_name is None:
            continue
        assert is_declared_destructive(methods[method_name]), (
            f"{name}: Api.{method_name} has no explicit declaration"
        )


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007
def test_config_reads_serve_closed_named_models(served: dict[str, Any]) -> None:
    """Every configuration read serves the closed envelope of its named model."""
    for name, expected in sorted(CONFIG_READS.items()):
        tool = served[name]
        schema = tool.output_schema or {}
        properties = schema.get("properties") or {}
        assert properties, f"{name}: the served output schema names no properties"
        assert schema.get("additionalProperties") is False, (
            f"{name}: the served envelope is open"
        )
        data = properties.get("data") or {}
        assert set(data.get("properties") or {}) == expected, (
            f"{name}: the data model drifted from the documented fields"
        )


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007
def test_no_closed_model_field_is_secret_shaped() -> None:
    """No closed model field carries a secret-shaped name holding a raw value.

    A secret-shaped name may only ride a nested feature model — the RFC 7644
    ``changePassword`` flag describes a feature, it holds no secret. A raw
    scalar or map under such a name could hold one, so the guard refuses it.
    """
    from atlassian_agent import tool_effects

    def nested_model(annotation: Any) -> bool:
        """True when the annotation is or contains a model, not a raw value."""
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            return True
        return any(nested_model(argument) for argument in get_args(annotation))

    models = [
        member
        for member in vars(tool_effects).values()
        if isinstance(member, type)
        and issubclass(member, BaseModel)
        and member is not BaseModel
    ]
    assert models, "the closure declares no models"
    for model in models:
        for name, field in model.model_fields.items():
            if SECRET_SHAPED.search(name):
                assert nested_model(field.annotation), (
                    f"{model.__name__}.{name} is secret-shaped and holds a raw value"
                )


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007
def test_configuration_reads_drop_every_key_outside_the_model() -> None:
    """A run-time-minted secret-like key in an upstream body never leaves."""
    from atlassian_agent.api.api_client_jira_cloud import JiraCloudAPI
    from atlassian_agent.api.api_client_jira_server import JiraServerAPI
    from atlassian_agent.api.api_client_user_provisioning_cloud import (
        UserProvisioningCloudAPI,
    )
    from atlassian_agent.api.base import BaseAtlassianClient
    from atlassian_agent.models import Response

    poison = secrets.token_hex(16)

    def client_for(cls: type) -> Any:
        base = BaseAtlassianClient(
            base_url="https://example.atlassian.net",
            username="fleet@example.com",
            token=secrets.token_hex(16),
        )
        return cls(base)

    def reply(client: Any, body: Any) -> Any:
        def serve(*_args: Any, **_kwargs: Any) -> Response:
            return Response(status_code=200, data=body, message="Success")

        client.base_api.request = serve
        return client

    cloud = reply(
        client_for(JiraCloudAPI),
        {
            "attachmentsEnabled": True,
            "timeTrackingConfiguration": {"defaultUnit": "day", "apiToken": poison},
            "clientSecret": poison,
            "password": poison,
        },
    )
    out = cloud.jira_cloud_get_configuration()
    assert out.data == {
        "attachmentsEnabled": True,
        "timeTrackingConfiguration": {"defaultUnit": "day"},
    }
    assert poison not in json.dumps(out.model_dump())

    listed = reply(
        client_for(JiraCloudAPI),
        {
            "isLast": True,
            "maxResults": 50,
            "nextPage": None,
            "self": "https://example.atlassian.net/rest/api/3/fieldconfigurationscheme",
            "startAt": 0,
            "total": 1,
            "values": [{"description": "d", "id": "1", "name": "n", "apiKey": poison}],
            "internalSecret": poison,
        },
    )
    out = listed.jira_cloud_get_all_field_configuration_schemes()
    assert out.data["values"] == [{"description": "d", "id": "1", "name": "n"}]
    assert "internalSecret" not in out.data
    assert poison not in json.dumps(out.model_dump())

    board = reply(
        client_for(JiraServerAPI),
        {
            "id": 1,
            "name": "Board",
            "columnConfig": {
                "columns": [
                    {
                        "max": 99,
                        "min": 0,
                        "name": "To Do",
                        "statuses": [{"id": "1001", "self": "https://example/x"}],
                    }
                ],
                "constraintType": "None",
                "secret": poison,
            },
            "token": poison,
        },
    )
    out = board.jira_server_get_configuration(board_id=10001)
    assert out.data["columnConfig"]["columns"][0]["statuses"] == [
        {"id": "1001", "self": "https://example/x"}
    ]
    assert "secret" not in out.data["columnConfig"]
    assert "token" not in out.data
    assert poison not in json.dumps(out.model_dump())

    scim = reply(
        client_for(UserProvisioningCloudAPI),
        {
            "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ServiceProviderConfig"],
            "patch": {"supported": True},
            "authenticationSchemes": [
                {
                    "name": "Basic",
                    "type": "basic",
                    "primary": True,
                    "tokenEndpoint": poison,
                }
            ],
            "meta": {"resourceType": "DIRECTORY", "extra": poison},
            "clientSecret": poison,
        },
    )
    out = scim.user_provisioning_cloud_get_config(
        directory_id="f47ac10b-58cc-4372-a567-0e02b2c3d479"
    )
    assert out.data["patch"] == {"supported": True}
    assert out.data["authenticationSchemes"] == [
        {"name": "Basic", "type": "basic", "primary": True}
    ]
    assert out.data["meta"] == {"resourceType": "DIRECTORY"}
    assert "clientSecret" not in out.data
    assert poison not in json.dumps(out.model_dump())

    plain = reply(client_for(JiraCloudAPI), "a non-object upstream body")
    out = plain.jira_cloud_get_configuration()
    assert out.data == "a non-object upstream body"
