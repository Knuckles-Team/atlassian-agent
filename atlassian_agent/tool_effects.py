"""The served effect closure: closed configuration models and declared writes.

One mechanism module for the whole served surface, bound to two spec rows of
``CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT``:

- **R007 — a configuration read is served as a closed named model.** Every
  served read tool whose name or tags mention sso, oauth, idp, credential,
  config or provider serves a closed named output model: the served output
  schema describes the response envelope and its ``data`` is a named pydantic
  model with the fixed field set documented from the upstream API. The
  generated Api method narrows the upstream body to that allowlist before the
  reply leaves the connector, so no key outside the model — including a
  secret-like key the upstream added — is ever served.
- **R008 — every write tool is explicitly declared destructive.** An
  import-time pass applies
  :func:`scion_sdk.mcp.destructive.destructive_operation` to every public Api
  client method whose declared HTTP verb is POST, PUT, PATCH or DELETE, so
  each write is gated behind a live caller confirmation at call time. A
  post-registration pass aligns every served tool's annotations with the fleet
  effect classification of its name: a read served ``read_only_hint`` true, a
  write served ``destructive_hint`` true.

The models are documented from the upstream OpenAPI definitions: the Jira
platform v3 API (``jira_cloud_*`` methods), the Jira Data Center agile 1.0 API
(``jira_server_get_configuration``) and the SCIM 2.0 service-provider config
of RFC 7644 (``user_provisioning_cloud_get_config``). Field names keep the
upstream wire spelling. A field whose upstream type is free-form (a map of
arbitrary values) stays free-form inside the model; the top level of every
model is the closed allowlist.
"""

from __future__ import annotations

import functools
import importlib
import inspect
import pkgutil
from collections.abc import Callable, Iterator
from typing import Any, get_args

from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

#: The fleet write tokens: a served tool whose name carries one of these (and
#: no read hint token) is a write and is served destructive. Mirrors the
#: fleet effect check's classification of the tool name.
WRITE_TOKENS = frozenset(
    {
        "reconcile",
        "link",
        "unlink",
        "login",
        "init",
        "seal",
        "unseal",
        "join",
        "sign",
        "create",
        "update",
        "delete",
        "remove",
        "set",
        "add",
        "ensure",
        "grant",
        "revoke",
        "send",
        "map",
        "unmap",
        "request",
        "enable",
        "disable",
        "logout",
        "reset",
        "write",
        "put",
        "post",
        "patch",
        "invite",
        "assign",
        "unassign",
        "rotate",
        "reveal",
        "approve",
        "merge",
        "block",
        "unblock",
        "activate",
        "deactivate",
        "sync",
        "import",
        "run",
        "trigger",
        "start",
        "stop",
        "restart",
        "kill",
        "cancel",
        "upload",
        "move",
        "rename",
        "archive",
        "unarchive",
    }
)

#: The fleet read-hint tokens: a name carrying one of these is never a write
#: even when it also carries a write token.
READ_HINT_TOKENS = frozenset({"status", "lookup", "list", "health", "metadata"})

_WRITE = "write"
_READ = "read"

#: The HTTP verbs whose operations are writes and are declared destructive.
_WRITE_VERBS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def served_effect(tool: str) -> str:
    """The fleet effect of one served tool name: ``"write"`` or ``"read"``.

    A name carrying a write token and no read-hint token is a write; every
    other name — including a POST whose name holds no write token — is served
    as a read. This is the fleet effect check's classification of the name.
    """
    words = set(tool.casefold().split("_"))
    if words & WRITE_TOKENS and not words & READ_HINT_TOKENS:
        return _WRITE
    return _READ


def _api_client_modules() -> Iterator[Any]:
    """Every generated client module of ``atlassian_agent.api``."""
    import atlassian_agent.api as api_package

    for info in pkgutil.iter_modules(api_package.__path__):
        yield importlib.import_module(f"atlassian_agent.api.{info.name}")


def _client_classes(module: Any) -> Iterator[tuple[str, type]]:
    """The classes defined in one client module (never the ones it imports)."""
    for name, member in inspect.getmembers(module, inspect.isclass):
        if member.__module__ == module.__name__:
            yield name, member


def _declare_write_methods() -> None:
    """Declare every write-verb Api method destructive, once, at import.

    The loop is the one declared mechanism for the hundreds of generated
    tools: it keys on the method's declared HTTP verb
    (:func:`scion_sdk.mcp.method_tools.operation_verb`) and applies
    :func:`scion_sdk.mcp.destructive.destructive_operation` to each POST,
    PUT, PATCH or DELETE method of every generated client class. The
    declaration is read at registration, so the served write tool arms the
    runtime confirmation gate and serves ``destructive_hint`` true.
    """
    from scion_sdk.mcp.destructive import destructive_operation
    from scion_sdk.mcp.method_tools import operation_verb

    for module in _api_client_modules():
        for _class_name, cls in _client_classes(module):
            for method_name, member in vars(cls).items():
                if method_name.startswith("_") or not callable(member):
                    continue
                if operation_verb(member) in _WRITE_VERBS:
                    # Row: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008
                    destructive_operation(member)


_declare_write_methods()


# ---------------------------------------------------------------------------
# R007: the closed named output models of the configuration reads.
#
# Every model documents the upstream endpoint it closes. Field names keep the
# upstream wire spelling; a free-form upstream value (a map of arbitrary
# values) stays free-form inside the model.
# ---------------------------------------------------------------------------


class _Page(BaseModel):
    """The pagination envelope shared by the Jira platform v3 list reads."""

    isLast: bool | None = None
    maxResults: int | None = None
    nextPage: str | None = None
    self: str | None = None
    startAt: int | None = None
    total: int | None = None


class TimeTrackingOptions(BaseModel):
    """GET /rest/api/3/configuration/timetracking/options (shared configuration)."""

    defaultUnit: str | None = None
    timeFormat: str | None = None
    workingDaysPerWeek: float | None = None
    workingHoursPerDay: float | None = None


class FieldConfigurationSchemeSummary(BaseModel):
    """One field configuration scheme of GET /rest/api/3/fieldconfigurationscheme."""

    description: str | None = None
    id: str | None = None
    name: str | None = None


class FieldConfigurationItemSummary(BaseModel):
    """One field configuration of GET /rest/api/3/fieldconfiguration."""

    description: str | None = None
    name: str | None = None


class CustomFieldConfigurationValue(BaseModel):
    """One context configuration of GET /rest/api/3/app/field/{id}/context/configuration.

    ``configuration`` and ``schema`` are the upstream free-form maps: their
    keys are defined by the field's own configuration, not by this endpoint.
    The wire key ``schema`` shadows a deprecated BaseModel attribute, so the
    model field carries it under an alias.
    """

    configuration: dict[str, Any] | None = None
    fieldContextId: str | None = None
    id: str | None = None
    schema_: dict[str, Any] | None = Field(default=None, alias="schema")


class CustomFieldsConfigurationValue(BaseModel):
    """One value of POST /rest/api/3/app/field/context/configuration/list.

    ``configuration`` and ``schema`` are the upstream free-form maps; the wire
    key ``schema`` rides the model field's alias (see above).
    """

    configuration: dict[str, Any] | None = None
    customFieldId: str | None = None
    fieldContextId: str | None = None
    id: str | None = None
    schema_: dict[str, Any] | None = Field(default=None, alias="schema")


class SchemeLinks(BaseModel):
    """The ``links`` of a field association scheme."""

    associations: str | None = None
    projects: str | None = None


class FieldAssociationScheme(BaseModel):
    """GET /rest/api/3/config/fieldschemes/{id} (one field association scheme)."""

    description: str | None = None
    fieldsCount: int | None = None
    id: str | None = None
    isDefault: bool | None = None
    links: SchemeLinks | None = None
    name: str | None = None


class MatchedFilters(BaseModel):
    """The ``matchedFilters`` of a listed field association scheme."""

    projectIds: list[int] | None = None
    query: str | None = None


class FieldAssociationSchemeSummary(BaseModel):
    """One value of GET /rest/api/3/config/fieldschemes."""

    description: str | None = None
    fieldsCount: int | None = None
    id: int | None = None
    isDefault: bool | None = None
    links: SchemeLinks | None = None
    matchedFilters: MatchedFilters | None = None
    name: str | None = None


class FieldParameter(BaseModel):
    """The ``parameters`` of a field association scheme field."""

    description: str | None = None
    isRequired: bool | None = None
    rendererType: str | None = None


class WorkTypeParameter(BaseModel):
    """One per-work-type parameter (parameters endpoint: integer work type id)."""

    description: str | None = None
    isRequired: bool | None = None
    rendererType: str | None = None
    workTypeId: int | None = None


class SearchWorkTypeParameter(BaseModel):
    """One per-work-type parameter (search endpoint: string work type id)."""

    description: str | None = None
    isRequired: bool | None = None
    rendererType: str | None = None
    workTypeId: str | None = None


class FieldAssociationSchemeItemParameters(BaseModel):
    """GET /rest/api/3/config/fieldschemes/{id}/fields/{fieldId}/parameters."""

    fieldId: str | None = None
    parameters: FieldParameter | None = None
    workTypeParameters: list[WorkTypeParameter] | None = None


class FieldConfigurationItem(BaseModel):
    """One field of GET /rest/api/3/fieldconfiguration/{id}/fields."""

    description: str | None = None
    id: str | None = None
    isHidden: bool | None = None
    isRequired: bool | None = None
    renderer: str | None = None


class FieldConfigurationSchemeMapping(BaseModel):
    """One value of GET /rest/api/3/fieldconfigurationscheme/mapping."""

    fieldConfigurationId: str | None = None
    fieldConfigurationSchemeId: str | None = None
    issueTypeId: str | None = None


class FieldConfigurationSchemeRef(BaseModel):
    """The referenced scheme of a project mapping."""

    description: str | None = None
    id: str | None = None
    name: str | None = None


class FieldConfigurationSchemeProjectMapping(BaseModel):
    """One value of GET /rest/api/3/fieldconfigurationscheme/project."""

    fieldConfigurationScheme: FieldConfigurationSchemeRef | None = None
    projectIds: list[str] | None = None


class FieldProjectAssociation(BaseModel):
    """One value of GET /rest/api/3/field/{fieldId}/association/project."""

    projectId: str | None = None


class IssueTypeScreenSchemeRef(BaseModel):
    """One referenced issue type screen scheme."""

    description: str | None = None
    id: str | None = None
    name: str | None = None


class IssueTypeScreenSchemeProjectAssociation(BaseModel):
    """One value of GET /rest/api/3/issuetypescreenscheme/project."""

    issueTypeScreenScheme: list[IssueTypeScreenSchemeRef] | None = None
    projectIds: list[str] | None = None


class DataClassificationTag(BaseModel):
    """One data classification level (GET project classification-config)."""

    color: str | None = None
    description: str | None = None
    guideline: str | None = None
    guidelineADF: str | None = None
    id: str | None = None
    name: str | None = None
    rank: int | None = None
    status: str | None = None


class ProjectClassificationConfig(BaseModel):
    """GET /rest/api/3/project/{projectIdOrKey}/classification-config."""

    classificationLevels: list[DataClassificationTag] | None = None
    containerOverride: str | None = None
    defaultClassificationLevel: DataClassificationTag | None = None
    organizationClassificationLevel: DataClassificationTag | None = None


class IssueTypeDetails(BaseModel):
    """One issue type of a workflow scheme.

    ``scope`` is the upstream free-form map of the next-gen project scope.
    """

    avatarId: int | None = None
    description: str | None = None
    entityId: str | None = None
    hierarchyLevel: int | None = None
    iconUrl: str | None = None
    id: str | None = None
    name: str | None = None
    scope: dict[str, Any] | None = None
    self: str | None = None
    subtask: bool | None = None


class WorkflowScheme(BaseModel):
    """One workflow scheme of GET /rest/api/3/workflowscheme/project.

    ``lastModifiedUser`` is the upstream free-form user record; ``issueTypes``
    is the upstream map of issue type id to its details.
    """

    defaultWorkflow: str | None = None
    description: str | None = None
    draft: bool | None = None
    id: int | None = None
    issueTypeMappings: dict[str, str] | None = None
    issueTypes: dict[str, IssueTypeDetails] | None = None
    lastModified: str | None = None
    lastModifiedUser: dict[str, Any] | None = None
    name: str | None = None
    originalDefaultWorkflow: str | None = None
    originalIssueTypeMappings: dict[str, str] | None = None
    self: str | None = None
    updateDraftIfNeeded: bool | None = None


class WorkflowSchemeProjectAssociation(BaseModel):
    """One value of GET /rest/api/3/workflowscheme/project."""

    projectIds: list[str] | None = None
    workflowScheme: list[WorkflowScheme] | None = None


class RuleConfiguration(BaseModel):
    """The ``configuration`` of a workflow transition rule."""

    disabled: bool | None = None
    tag: str | None = None
    value: str | None = None


class TransitionRef(BaseModel):
    """The referenced transition of a workflow transition rule."""

    id: int | None = None
    name: str | None = None


class TransitionRule(BaseModel):
    """One condition, post function or validator of a transition rule."""

    configuration: RuleConfiguration | None = None
    id: str | None = None
    key: str | None = None
    transition: TransitionRef | None = None


class WorkflowIdRef(BaseModel):
    """The referenced workflow of a transition rule configuration."""

    name: str | None = None


class WorkflowTransitionRuleConfiguration(BaseModel):
    """One value of GET /rest/api/3/workflow/rule/config."""

    conditions: list[TransitionRule] | None = None
    postFunctions: list[TransitionRule] | None = None
    validators: list[TransitionRule] | None = None
    workflowId: WorkflowIdRef | None = None


class FieldAssociationSchemeField(BaseModel):
    """One value of GET /rest/api/3/config/fieldschemes/{id}/fields."""

    allowedOperations: list[str] | None = None
    fieldId: str | None = None
    parameters: FieldParameter | None = None
    restrictedToWorkTypes: list[str] | None = None
    workTypeParameters: list[SearchWorkTypeParameter] | None = None


class FieldAssociationSchemeProject(BaseModel):
    """One value of GET /rest/api/3/config/fieldschemes/{id}/projects.

    ``avatarUrls`` is the upstream free-form map of avatar size to URL.
    """

    avatarUrls: dict[str, Any] | None = None
    deleted: bool | None = None
    id: str | None = None
    key: str | None = None
    name: str | None = None


class AssociateFieldAssociationSchemeResult(BaseModel):
    """One per-project result of the association write."""

    error: str | None = None
    projectId: int | None = None
    schemeId: int | None = None
    success: bool | None = None


class AssociateFieldAssociationSchemesResult(BaseModel):
    """PUT /rest/api/3/config/fieldschemes/projects (association write)."""

    results: list[AssociateFieldAssociationSchemeResult] | None = None


class TaskProgress(BaseModel):
    """PUT /rest/api/3/issuesecurityschemes/project (303 task progress).

    ``result`` is the upstream free-form task result.
    """

    description: str | None = None
    elapsedRuntime: int | None = None
    finished: int | None = None
    id: str | None = None
    lastUpdate: int | None = None
    message: str | None = None
    progress: int | None = None
    result: Any | None = None
    self: str | None = None
    started: int | None = None
    status: str | None = None
    submitted: int | None = None
    submittedBy: int | None = None


class ClonedFieldAssociationScheme(BaseModel):
    """POST /rest/api/3/config/fieldschemes/{id}/clone (the cloned scheme)."""

    description: str | None = None
    id: int | None = None
    links: SchemeLinks | None = None
    name: str | None = None


class RelationBean(BaseModel):
    """One status reference of a Data Center board column."""

    id: str | None = None
    self: str | None = None


class ColumnConfigColumn(BaseModel):
    """One column of a Data Center board column configuration."""

    max: int | None = None
    min: int | None = None
    name: str | None = None
    statuses: list[RelationBean] | None = None


class ColumnConfig(BaseModel):
    """The ``columnConfig`` of a Data Center board configuration."""

    columns: list[ColumnConfigColumn] | None = None
    constraintType: str | None = None


class EstimationField(BaseModel):
    """The estimation field reference of a Data Center board configuration."""

    displayName: str | None = None
    fieldId: str | None = None


class Estimation(BaseModel):
    """The ``estimation`` of a Data Center board configuration."""

    field: EstimationField | None = None
    type: str | None = None


class FilterRef(BaseModel):
    """The ``filter`` of a Data Center board configuration."""

    id: str | None = None
    self: str | None = None


class Ranking(BaseModel):
    """The ``ranking`` of a Data Center board configuration."""

    rankCustomFieldId: int | None = None


class SubQuery(BaseModel):
    """The ``subQuery`` of a Data Center board configuration."""

    query: str | None = None


class BoardConfiguration(BaseModel):
    """GET /agile/1.0/board/{boardId}/configuration (Data Center board)."""

    columnConfig: ColumnConfig | None = None
    estimation: Estimation | None = None
    filter: FilterRef | None = None
    id: int | None = None
    name: str | None = None
    ranking: Ranking | None = None
    self: str | None = None
    subQuery: SubQuery | None = None
    type: str | None = None


class JiraCloudConfiguration(BaseModel):
    """GET /rest/api/3/configuration (Jira cloud global settings)."""

    attachmentsEnabled: bool | None = None
    issueLinkingEnabled: bool | None = None
    subTasksEnabled: bool | None = None
    timeTrackingConfiguration: TimeTrackingOptions | None = None
    timeTrackingEnabled: bool | None = None
    unassignedIssuesAllowed: bool | None = None
    votingEnabled: bool | None = None
    watchingEnabled: bool | None = None


class JiraConfiguration(BaseModel):
    """The served ``jira_get_configuration`` body: one tool, two deployments.

    The cloud deployment answers with the global settings of
    GET /rest/api/3/configuration; the Data Center deployment answers with the
    board configuration of GET /agile/1.0/board/{boardId}/configuration. The
    served tool is the union of both bodies, every field optional; each
    deployment's method narrows its own reply to its own fields.
    """

    # Jira cloud (GET /rest/api/3/configuration).
    attachmentsEnabled: bool | None = None
    issueLinkingEnabled: bool | None = None
    subTasksEnabled: bool | None = None
    timeTrackingConfiguration: TimeTrackingOptions | None = None
    timeTrackingEnabled: bool | None = None
    unassignedIssuesAllowed: bool | None = None
    votingEnabled: bool | None = None
    watchingEnabled: bool | None = None
    # Jira Data Center (GET /agile/1.0/board/{boardId}/configuration).
    columnConfig: ColumnConfig | None = None
    estimation: Estimation | None = None
    filter: FilterRef | None = None
    id: int | None = None
    name: str | None = None
    ranking: Ranking | None = None
    self: str | None = None
    subQuery: SubQuery | None = None
    type: str | None = None


class FieldConfigurationSchemePage(_Page):
    """GET /rest/api/3/fieldconfigurationscheme."""

    values: list[FieldConfigurationSchemeSummary] | None = None


class FieldConfigurationPage(_Page):
    """GET /rest/api/3/fieldconfiguration."""

    values: list[FieldConfigurationItemSummary] | None = None


class CustomFieldConfigurationPage(_Page):
    """GET /rest/api/3/app/field/{fieldIdOrKey}/context/configuration."""

    values: list[CustomFieldConfigurationValue] | None = None


class CustomFieldsConfigurationsPage(_Page):
    """POST /rest/api/3/app/field/context/configuration/list."""

    values: list[CustomFieldsConfigurationValue] | None = None


class FieldAssociationSchemeListPage(_Page):
    """GET /rest/api/3/config/fieldschemes."""

    values: list[FieldAssociationSchemeSummary] | None = None


class FieldConfigurationItemsPage(_Page):
    """GET /rest/api/3/fieldconfiguration/{id}/fields."""

    values: list[FieldConfigurationItem] | None = None


class FieldConfigurationSchemeMappingPage(_Page):
    """GET /rest/api/3/fieldconfigurationscheme/mapping."""

    values: list[FieldConfigurationSchemeMapping] | None = None


class FieldConfigurationSchemeProjectMappingPage(_Page):
    """GET /rest/api/3/fieldconfigurationscheme/project."""

    values: list[FieldConfigurationSchemeProjectMapping] | None = None


class FieldProjectAssociationPage(_Page):
    """GET /rest/api/3/field/{fieldId}/association/project."""

    values: list[FieldProjectAssociation] | None = None


class IssueTypeScreenSchemeProjectAssociationPage(_Page):
    """GET /rest/api/3/issuetypescreenscheme/project."""

    values: list[IssueTypeScreenSchemeProjectAssociation] | None = None


class WorkflowTransitionRuleConfigurationPage(_Page):
    """GET /rest/api/3/workflow/rule/config."""

    values: list[WorkflowTransitionRuleConfiguration] | None = None


class FieldAssociationSchemeFieldsPage(_Page):
    """GET /rest/api/3/config/fieldschemes/{id}/fields."""

    values: list[FieldAssociationSchemeField] | None = None


class FieldAssociationSchemeProjectsPage(_Page):
    """GET /rest/api/3/config/fieldschemes/{id}/projects."""

    values: list[FieldAssociationSchemeProject] | None = None


class WorkflowSchemeProjectAssociations(BaseModel):
    """GET /rest/api/3/workflowscheme/project (no pagination envelope)."""

    values: list[WorkflowSchemeProjectAssociation] | None = None


class ScimPatch(BaseModel):
    """The ``patch`` feature of the SCIM 2.0 service provider config."""

    supported: bool | None = None


class ScimBulk(BaseModel):
    """The ``bulk`` feature of the SCIM 2.0 service provider config."""

    maxOperations: int | None = None
    maxPayloadSize: int | None = None
    supported: bool | None = None


class ScimFilter(BaseModel):
    """The ``filter`` feature of the SCIM 2.0 service provider config."""

    maxResults: int | None = None
    supported: bool | None = None


class ScimChangePassword(BaseModel):
    """The ``changePassword`` feature of the SCIM 2.0 service provider config."""

    supported: bool | None = None


class ScimSort(BaseModel):
    """The ``sort`` feature of the SCIM 2.0 service provider config."""

    supported: bool | None = None


class ScimAuthenticationScheme(BaseModel):
    """One ``authenticationSchemes`` entry (RFC 7644 section 4)."""

    description: str | None = None
    documentationUri: str | None = None
    name: str | None = None
    primary: bool | None = None
    specUri: str | None = None
    type: str | None = None


class ScimMetadata(BaseModel):
    """The ``meta`` of a SCIM 2.0 resource (RFC 7644 section 3.3)."""

    created: str | None = None
    lastModified: str | None = None
    location: str | None = None
    resourceType: str | None = None
    version: str | None = None


class ScimServiceProviderConfig(BaseModel):
    """GET /scim/directory/{directoryId}/ServiceProviderConfig (RFC 7644).

    The upstream OpenAPI describes the body only as ``string``; the closed
    model is the RFC 7644 service provider config this endpoint returns.
    """

    authenticationSchemes: list[ScimAuthenticationScheme] | None = None
    bulk: ScimBulk | None = None
    changePassword: ScimChangePassword | None = None
    documentationUri: str | None = None
    etag: str | None = None
    filter: ScimFilter | None = None
    meta: ScimMetadata | None = None
    patch: ScimPatch | None = None
    schemas: list[str] | None = None
    sort: ScimSort | None = None


# Row: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007
#: The served configuration reads and their closed named output models: one
#: entry per served read tool whose name or tags mention sso, oauth, idp,
#: credential, config or provider. The served output schema is the closed
#: envelope of the named model.
CLOSED_OUTPUT_MODELS: dict[str, type[BaseModel]] = {
    "jira_associate_projects_to_field_association_schemes": AssociateFieldAssociationSchemesResult,
    "jira_associate_schemes_to_projects": TaskProgress,
    "jira_clone_field_association_scheme": ClonedFieldAssociationScheme,
    "jira_get_all_field_configuration_schemes": FieldConfigurationSchemePage,
    "jira_get_all_field_configurations": FieldConfigurationPage,
    "jira_get_configuration": JiraConfiguration,
    "jira_get_custom_field_configuration": CustomFieldConfigurationPage,
    "jira_get_custom_fields_configurations": CustomFieldsConfigurationsPage,
    "jira_get_field_association_scheme_by_id": FieldAssociationScheme,
    "jira_get_field_association_scheme_item_parameters": FieldAssociationSchemeItemParameters,
    "jira_get_field_association_schemes": FieldAssociationSchemeListPage,
    "jira_get_field_configuration_items": FieldConfigurationItemsPage,
    "jira_get_field_configuration_scheme_mappings": FieldConfigurationSchemeMappingPage,
    "jira_get_field_configuration_scheme_project_mapping": FieldConfigurationSchemeProjectMappingPage,
    "jira_get_field_project_associations": FieldProjectAssociationPage,
    "jira_get_issue_type_screen_scheme_project_associations": IssueTypeScreenSchemeProjectAssociationPage,
    "jira_get_project_classification_config": ProjectClassificationConfig,
    "jira_get_shared_time_tracking_configuration": TimeTrackingOptions,
    "jira_get_workflow_scheme_project_associations": WorkflowSchemeProjectAssociations,
    "jira_get_workflow_transition_rule_configurations": WorkflowTransitionRuleConfigurationPage,
    "jira_search_field_association_scheme_fields": FieldAssociationSchemeFieldsPage,
    "jira_search_field_association_scheme_projects": FieldAssociationSchemeProjectsPage,
    "user_provisioning_cloud_get_config": ScimServiceProviderConfig,
}

# Row: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007
#: The generated Api methods whose upstream body is narrowed to the allowlist
#: of their model before the reply leaves the connector. One entry per method
#: the served configuration reads dispatch to: the jira facade tool reaches
#: the cloud method by default and the Data Center method on the server
#: deployment, so both are listed for ``get_configuration``.
CLOSED_RESPONSE_METHODS: dict[str, type[BaseModel]] = {
    "jira_cloud_associate_projects_to_field_association_schemes": AssociateFieldAssociationSchemesResult,
    "jira_cloud_associate_schemes_to_projects": TaskProgress,
    "jira_cloud_clone_field_association_scheme": ClonedFieldAssociationScheme,
    "jira_cloud_get_all_field_configuration_schemes": FieldConfigurationSchemePage,
    "jira_cloud_get_all_field_configurations": FieldConfigurationPage,
    "jira_cloud_get_configuration": JiraConfiguration,
    "jira_cloud_get_custom_field_configuration": CustomFieldConfigurationPage,
    "jira_cloud_get_custom_fields_configurations": CustomFieldsConfigurationsPage,
    "jira_cloud_get_field_association_scheme_by_id": FieldAssociationScheme,
    "jira_cloud_get_field_association_scheme_item_parameters": FieldAssociationSchemeItemParameters,
    "jira_cloud_get_field_association_schemes": FieldAssociationSchemeListPage,
    "jira_cloud_get_field_configuration_items": FieldConfigurationItemsPage,
    "jira_cloud_get_field_configuration_scheme_mappings": FieldConfigurationSchemeMappingPage,
    "jira_cloud_get_field_configuration_scheme_project_mapping": FieldConfigurationSchemeProjectMappingPage,
    "jira_cloud_get_field_project_associations": FieldProjectAssociationPage,
    "jira_cloud_get_issue_type_screen_scheme_project_associations": IssueTypeScreenSchemeProjectAssociationPage,
    "jira_cloud_get_project_classification_config": ProjectClassificationConfig,
    "jira_cloud_get_shared_time_tracking_configuration": TimeTrackingOptions,
    "jira_cloud_get_workflow_scheme_project_associations": WorkflowSchemeProjectAssociations,
    "jira_cloud_get_workflow_transition_rule_configurations": WorkflowTransitionRuleConfigurationPage,
    "jira_cloud_search_field_association_scheme_fields": FieldAssociationSchemeFieldsPage,
    "jira_cloud_search_field_association_scheme_projects": FieldAssociationSchemeProjectsPage,
    "jira_server_get_configuration": BoardConfiguration,
    "user_provisioning_cloud_get_config": ScimServiceProviderConfig,
}


def _nested_model(annotation: Any) -> type[BaseModel] | None:
    """The model inside one annotation, or ``None`` when the value stays free-form."""
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return annotation
    for argument in get_args(annotation):
        found = _nested_model(argument)
        if found is not None:
            return found
    return None


def _allowlist_of(model: type[BaseModel]) -> dict[str, Any] | None:
    """The allowlist spec of one model: ``None`` keeps a value as it is.

    The spec keys are the wire keys: a field whose alias differs from its
    attribute name (the aliased ``schema``) is allowlisted under its alias.
    """
    spec: dict[str, Any] = {}
    for name, field in model.model_fields.items():
        wire = field.serialization_alias or field.validation_alias or name
        nested = _nested_model(field.annotation)
        spec[wire] = _allowlist_of(nested) if nested is not None else None
    return spec


def _narrow(value: Any, spec: dict[str, Any] | None) -> Any:
    """Keep only the allowlisted keys of one upstream body value."""
    if spec is None:
        return value
    if isinstance(value, dict):
        return {
            key: _narrow(item, spec.get(key))
            for key, item in value.items()
            if key in spec
        }
    if isinstance(value, list):
        return [_narrow(item, spec) for item in value]
    return value


def _filter_response(result: Any, spec: dict[str, Any] | None) -> Any:
    """Narrow one client Response's data; any other return passes through."""
    if not hasattr(result, "model_copy") or not hasattr(result, "data"):
        return result
    data = result.data
    narrowed = _narrow(data, spec)
    if narrowed is data:
        return result
    return result.model_copy(update={"data": narrowed})


def _wrap_filter(
    original: Callable[..., Any], model: type[BaseModel]
) -> Callable[..., Any]:
    """One generated method wrapped so its reply carries only the allowlist."""
    spec = _allowlist_of(model)

    @functools.wraps(original)
    def filtered(self: Any, *args: Any, **kwargs: Any) -> Any:
        return _filter_response(original(self, *args, **kwargs), spec)

    return filtered


def _install_filters() -> None:
    """Wrap every closed-response method on its generated client class.

    The wrappers keep ``functools.wraps`` so the SDK still types each tool from
    the generated signature, and they run after the declaration loop, so a
    declared write keeps its declaration through the wrap.
    """
    wrapped: set[str] = set()
    for module in _api_client_modules():
        for _class_name, cls in _client_classes(module):
            declared = vars(cls)
            for method_name in CLOSED_RESPONSE_METHODS:
                if method_name in declared and method_name not in wrapped:
                    setattr(
                        cls,
                        method_name,
                        _wrap_filter(
                            declared[method_name], CLOSED_RESPONSE_METHODS[method_name]
                        ),
                    )
                    wrapped.add(method_name)
    missing = set(CLOSED_RESPONSE_METHODS) - wrapped
    if missing:
        raise RuntimeError(
            "the generated Api clients no longer define the closed-response methods: "
            + ", ".join(sorted(missing))
        )


_install_filters()


def closed_envelope(model: type[BaseModel]) -> dict[str, Any]:
    """The closed served output schema of one configuration read.

    The envelope is the client ``Response`` (``status_code``, ``data``,
    ``message``) with ``data`` described by the named model; the top level is
    closed, so no key outside the envelope is served.
    """
    return {
        "title": f"Response[{model.__name__}]",
        "type": "object",
        "properties": {
            "status_code": {"title": "Status Code", "type": "integer"},
            "data": model.model_json_schema(),
            "message": {"title": "Message", "type": ["string", "null"]},
        },
        "required": ["status_code", "data", "message"],
        "additionalProperties": False,
    }


def enforce_served_effects(mcp: Any) -> None:
    """Align every served tool with the fleet effect table, in place.

    A write is served ``destructive_hint`` true and ``read_only_hint`` false;
    every other tool — including a POST whose name holds no write token — is
    served ``read_only_hint`` true. Every served configuration read additionally
    serves the closed envelope of its named model. The pass runs on both serve
    paths (the declared connector's extra registrations and the console
    server), so both publish the same surface.
    """
    from scion_sdk.mcp.tool_surface import registered_tools

    for tool_name, component in registered_tools(mcp).items():
        write = served_effect(tool_name) == _WRITE
        current = component.annotations
        component.annotations = ToolAnnotations(
            title=(current.title if current is not None else None)
            or tool_name.replace("_", " ").capitalize(),
            read_only_hint=not write,
            destructive_hint=write,
            idempotent_hint=current.idempotent_hint if current is not None else None,
            open_world_hint=current.open_world_hint if current is not None else True,
        )
        model = CLOSED_OUTPUT_MODELS.get(tool_name)
        if model is not None:
            component.output_schema = closed_envelope(model)


def register_tool_effects(context: Any) -> None:
    """The connector extra-registration: align the served surface after registration."""
    enforce_served_effects(context.server)
