export interface NotionPublishResponse {
  notion_url: string;
  title: string;
}

export type RouteChoice =
  | "retrieve_only"
  | "retrieve_and_scan"
  | "respond_directly";

export type FollowUpIntent =
  | "generate_brief"
  | "revise_brief"
  | "show_evidence"
  | "explain_reasoning";

export interface RetrievedChunk {
  source: string;
  document_type: string;
  content: string;
  chunk_id?: string | null;
  score?: number | null;
}

export interface CompetitiveSignal {
  competitor: string;
  theme: string;
  channel_usage: string[];
  creative_angle: string;
  timing?: string | null;
  takeaway: string;
}

export interface OutputPaths {
  markdown_path?: string | null;
  json_path?: string | null;
}

export interface AgentResult {
  user_query: string;
  route_choice?: RouteChoice | null;
  planner_rationale?: string | null;
  retrieved_context: RetrievedChunk[];
  competitive_signals: CompetitiveSignal[];
  draft_brief?: string | null;
  grounding_notes: string[];
  output_paths?: OutputPaths | null;
  final_answer?: string | null;
}

export interface ConversationTurn {
  role: "user" | "assistant";
  content: string;
  intent?: FollowUpIntent | null;
}

export interface ChatResponse {
  session_id: string;
  intent: FollowUpIntent;
  agent_state: AgentResult;
  assistant_message: string;
  conversation_history: ConversationTurn[];
}
