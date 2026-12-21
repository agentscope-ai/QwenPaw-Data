# -*- coding: utf-8 -*-
from __future__ import annotations

from agentscope.agent._config import ContextConfig, ReActConfig
from agentscope.model import ChatModelBase
from agentscope.middleware import MiddlewareBase
from qwenpaw_data.host.core.applications import application_for
from agentscope.state import AgentState
from agentscope.tool import Toolkit

from qwenpaw_data.host.core.agent.qwenpaw_data_agent import QwenPawDataAgent
from qwenpaw_data.host.core.agent.middleware.rollout import RolloutTraceMiddleware
from qwenpaw_data.host.core.agent.spawn_subagent import SpawnSubagent
from qwenpaw_data.host.core.agent.middleware.parent_call_id import (
    BindParentCallIdMiddleware,
)
from qwenpaw_data.host.core.constants import is_spawn_subagent_enabled
from qwenpaw_data.host.core.agent.middleware import (
    CompressTriggerMiddleware,
    ConfirmedSettlementPromptMiddleware,
    ContextUsageMiddleware,
    QwenPawDataPromptMiddleware,
    DatasourcePromptMiddleware,
    FollowUpMiddleware,
    GlobalMemoryPromptMiddleware,
    TracingMiddleware,
    PlanPromptMiddleware,
    QueryLogMiddleware,
    SettlementDetectionMiddleware,
    SkillEvolutionDetectionMiddleware,
    SqlArtifactMiddleware,
    SteerMiddleware,
    ToolConfirmationMiddleware,
    ToolTimeoutMiddleware,
    TraceForwardMiddleware,
    UiMiddleware,
)
from qwenpaw_data.host.core.agent.tools import (
    AskUserQuestionTool,
    CronJobTool,
)
from qwenpaw_data.host.core.agent.tools.plan_tools import build_plan_tools
from qwenpaw_data.host.core.agent.tools.ui import build_ui_tools
from qwenpaw_data.host.core.domain.model_usage import ModelUsageSource
from qwenpaw_data.host.core.domain.ui import ui_tools_enabled
from qwenpaw_data.host.core.providers.factory import build_model
from qwenpaw_data.host.core.repositories.skill_store import SkillStoreRepo
from qwenpaw_data.host.core.runtime.context import RunContext
from qwenpaw_data.host.core.runtime.envelope import Envelope
from qwenpaw_data.host.core.settings import get_settings
from qwenpaw_data.host.core.utils.mcp import bind_mcp_tool_timeout


class RequiredSkillsMiddleware(MiddlewareBase):
    """Eagerly load a profile's required skills from the native versioned store."""
    def __init__(self, context):
        self.context = context

    async def on_system_prompt(self, agent, current_prompt):
        application = application_for(self.context.paths.agent_id)
        names = getattr(application, "required_skills", ())
        store = SkillStoreRepo(self.context.paths.skills)
        documents = []
        for name in names:
            if name in self.context.disabled_skills:
                raise ValueError(f"Required skill is disabled: {name}")
            documents.extend(item.content for item in store.read_files(name)
                             if item.relative_path.endswith(".md"))
        return current_prompt + "\n\n" + "\n\n".join(documents)


def _middlewares(run_context: RunContext, envelope: Envelope) -> list:
    items = [
        BindParentCallIdMiddleware(),
        TracingMiddleware(run_context=run_context),
        SteerMiddleware(run_context=run_context),
        CompressTriggerMiddleware(run_context=run_context),
        QueryLogMiddleware(run_context=run_context),
    ]
    if ui_tools_enabled():
        items.append(UiMiddleware(run_context=run_context))
    items.extend(
        [
            ToolConfirmationMiddleware(run_context=run_context),
            ToolTimeoutMiddleware(run_context=run_context),
            SqlArtifactMiddleware(run_context=run_context),
            GlobalMemoryPromptMiddleware(run_context=run_context),
            QwenPawDataPromptMiddleware(run_context=run_context),
            DatasourcePromptMiddleware(run_context=run_context),
            ContextUsageMiddleware(envelope=envelope),
            TraceForwardMiddleware(
                run_context=run_context,
                envelope=envelope,
            ),
            FollowUpMiddleware(
                run_context=run_context,
                envelope=envelope,
            ),
            SettlementDetectionMiddleware(
                run_context=run_context,
                envelope=envelope,
            ),
            SkillEvolutionDetectionMiddleware(
                run_context=run_context,
                envelope=envelope,
            ),
            ConfirmedSettlementPromptMiddleware(
                run_context=run_context,
                envelope=envelope,
            ),
            PlanPromptMiddleware(),
            RequiredSkillsMiddleware(run_context),
        ]
    )
    return items


class DataAgentBuilder:
    """Build the production QwenPawDataAgent for a Console run."""

    def prepare_workspace(self, store: SkillStoreRepo) -> None:
        store.ensure_ready()

    async def build_toolkit(self, *, run_context: RunContext) -> Toolkit:
        workspace = run_context.workspace
        disabled = run_context.disabled_skills
        agent_id = run_context.paths.agent_id
        skills = await workspace.list_skills(agent_id=agent_id)
        config = run_context.user_runtime_config
        tool_timeout = (
            config.tool_timeout_seconds if config.tool_timeout_enabled else None
        )
        workspace_tools = await workspace.list_tools()
        application = application_for(agent_id)
        extra_tools = application.tools(run_context) if application else []
        if {t.name for t in workspace_tools} & {t.name for t in extra_tools}:
            raise ValueError("Application tool name collision")
        ui_tools = build_ui_tools(run_context)
        if {tool.name for tool in workspace_tools} & {tool.name for tool in ui_tools}:
            raise ValueError("UI tool name collision")
        mcps = [
            bind_mcp_tool_timeout(client, tool_timeout)
            for client in await run_context.list_mcps()
            if client.name not in getattr(application, "wrapped_mcps", ())
        ]
        enabled_skills = [skill for skill in skills if skill.name not in disabled]
        delegation_tools = []
        if is_spawn_subagent_enabled():
            if any(tool.name == SpawnSubagent.name for tool in workspace_tools):
                raise ValueError("Subagent tool name collision")
            delegation_tools.append(
                SpawnSubagent(
                    run_context=run_context,
                    workspace_tools=workspace_tools,
                    workspace_mcps=mcps,
                    workspace_skills=enabled_skills,
                )
            )
        return Toolkit(
            tools=[
                *workspace_tools,
                *extra_tools,
                *ui_tools,
                *build_plan_tools(),
                AskUserQuestionTool(),
                CronJobTool(run_context),
                *delegation_tools,
            ],
            mcps=mcps,
            skills_or_loaders=enabled_skills,
        )

    async def build(
        self,
        *,
        run_context: RunContext,
        envelope: Envelope,
        state: AgentState,
    ) -> QwenPawDataAgent:
        workspace = run_context.workspace
        toolkit = await self.build_toolkit(run_context=run_context)
        user_runtime_config = run_context.user_runtime_config

        def model_for_step(step: str) -> ChatModelBase:
            return build_model(
                user_runtime_config.default,
                usage=run_context.model_usage(ModelUsageSource.DATA_AGENT, step),
                parallel_tool_calls=get_settings().tools.parallel_enabled,
            )

        model = model_for_step("")
        middlewares = _middlewares(run_context, envelope)
        trace = RolloutTraceMiddleware.attach(run_context, model)
        if trace is not None:
            middlewares.append(trace)
            envelope.rollout = trace
        agent = QwenPawDataAgent(
            name="qwenpaw-data",
            system_prompt="",
            model=model,
            toolkit=toolkit,
            middlewares=middlewares,
            state=state,
            offloader=workspace,
            context_config=ContextConfig(
                reserve_ratio=user_runtime_config.context_reserve_ratio,
                tool_result_limit=user_runtime_config.tool_result_limit,
            ),
            # Re-raise CancelledError on stop so ChatRuntime records "canceled".
            react_config=ReActConfig(
                max_iters=user_runtime_config.react_max_iters,
                interruption_raise_cancelled_error=True,
            ),
            request_context=run_context.request_context,
        )
        for group in toolkit.tool_groups:
            for tool in group.tools:
                if isinstance(tool, SpawnSubagent):
                    tool.bind_parent(
                        agent,
                        envelope=envelope,
                        model_for_role=lambda role: model_for_step(f"subagent:{role}"),
                    )
        return agent
