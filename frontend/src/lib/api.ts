import type {
  LearningObservationsResponse,
  CuriosityCard,
  HumanValuesScenario,
  ActivityAttempt,
  MyAchievementsOut,
  RewardSummaryOut,
  MasteryOut,
  StudentProfile,
  StudentProfileUpdate,
  ImageUploadResponse,
  MapActivitiesResponse,
  MapAttemptOut,
  MapCompetencyProgress,
} from "@/types"

const TOKEN_KEY = "pt_token"

export interface AuthToken {
  access_token: string
  token_type: string
}

export function getToken(): string | null {
  if (typeof localStorage === "undefined") return null
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string | null) {
  if (typeof localStorage === "undefined") return
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export function register(data: {
  email: string
  username: string
  password: string
}): Promise<{ id: number; email: string; username: string }> {
  return json("/auth/register", {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

export function login(data: { email: string; password: string }): Promise<AuthToken> {
  return json("/auth/login", {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

export function getCurrentUser(): Promise<{
  id: number
  email: string
  username: string
}> {
  return json("/auth/me")
}

async function request(path: string, init: RequestInit = {}): Promise<Response> {
  const base = import.meta.env.DEV
    ? ""
    : (import.meta.env.VITE_API_URL ?? "").replace(/\/+$/, "")
  let apiPath = path.startsWith("/") ? path : `/${path}`
  if (apiPath.startsWith("/api/")) apiPath = apiPath.slice(4)
  const url = base
    ? `${base}${base.endsWith("/api") ? "" : "/api"}${apiPath}`
    : `/api${apiPath}`
  const token = getToken()
  const headers: Record<string, string> = {}
  if (token) headers.Authorization = `Bearer ${token}`
  return fetch(url, { ...init, headers: { ...headers, ...(init.headers as object) } })
}

export async function json<T = unknown>(
  path: string,
  init: RequestInit = {}
): Promise<T> {
  const res = await request(path, init)
  if (!res.ok) {
    const body = await res.text()
    let message = body || `Request failed with status ${res.status}`
    if (body) {
      try {
        const payload: unknown = JSON.parse(body)
        if (
          typeof payload === "object" &&
          payload !== null &&
          "detail" in payload &&
          typeof payload.detail === "string"
        ) {
          message = payload.detail
        }
      } catch (error) {
        if (!(error instanceof SyntaxError)) throw error
      }
    }
    throw new Error(message)
  }
  if (res.status === 204 || res.headers.get("content-length") === "0") {
    return undefined as unknown as T
  }
  return (await res.json()) as T
}

/* ---------- Courses ---------- */
export async function listCourses(): Promise<any[]> {
  return json("/courses")
}

export async function createCourse(data: {
  title: string
  description?: string
  grade_level?: string | null
  subject?: string | null
  curriculum_board?: string | null
}) {
  return json("/courses", {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

export async function getCourse(id: number) {
  return json(`/courses/${id}`)
}

/* ---------- Concepts ---------- */
export async function listConcepts(courseId: number): Promise<any[]> {
  return json(`/courses/${courseId}/concepts`)
}

export async function createConcept(
  courseId: number,
  data: {
    slug: string
    name: string
    description?: string
    skill_category?: string | null
    learning_objective?: string | null
    difficulty?: number
    order_index?: number
  }
) {
  return json(`/courses/${courseId}/concepts`, {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

/* ---------- Mastery ---------- */
export async function getMastery(courseId?: number): Promise<MasteryOut[]> {
  const qs = courseId ? `?course_id=${courseId}` : ""
  return json(`/mastery${qs}`)
}

/* ---------- Chat ---------- */
export async function createChatSession(courseId: number, title?: string): Promise<any> {
  return json("/chat/sessions", {
    method: "POST",
    body: JSON.stringify({ course_id: courseId, title }),
    headers: { "Content-Type": "application/json" },
  })
}

export async function listChatMessages(sessionId: number): Promise<any[]> {
  return json(`/chat/sessions/${sessionId}/messages`)
}

export async function listChatSessions(): Promise<import("@/types").ChatSession[]> {
  return json("/chat/sessions")
}

export function renameChatSession(sessionId: number, title: string): Promise<import("@/types").ChatSession> {
  return json(`/chat/sessions/${sessionId}`, {
    method: "PATCH",
    body: JSON.stringify({ title }),
    headers: { "Content-Type": "application/json" },
  })
}

export function deleteChatSession(sessionId: number): Promise<void> {
  return json(`/chat/sessions/${sessionId}`, { method: "DELETE" })
}

export async function createChatMessage(
  sessionId: number,
  data: { role: string; content: string; citations?: any[] }
): Promise<any> {
  return json(`/chat/sessions/${sessionId}/messages`, {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

export async function uploadChatImage(
  sessionId: number,
  file: File,
  message = "",
  onProgress?: (percent: number) => void,
): Promise<ImageUploadResponse> {
  const formData = new FormData()
  formData.append("file", file)
  if (message.trim()) {
    formData.append("message", message.trim())
  }

  onProgress?.(25)
  const res = await request(`/chat/sessions/${sessionId}/images`, {
    method: "POST",
    body: formData,
  })
  onProgress?.(85)

  if (!res.ok) {
    const body = await res.text()
    let detail = body || `Upload failed with status ${res.status}`
    if (body) {
      try {
        const parsed: unknown = JSON.parse(body)
        if (
          typeof parsed === "object" &&
          parsed !== null &&
          "detail" in parsed &&
          typeof parsed.detail === "string"
        ) {
          detail = parsed.detail
        }
      } catch (error) {
        if (!(error instanceof SyntaxError)) throw error
      }
    }
    throw new Error(detail)
  }

  const data = (await res.json()) as ImageUploadResponse
  onProgress?.(100)
  return data
}

/* ---------- Student profile ---------- */
export function getProfile(): Promise<StudentProfile> {
  return json("/profile")
}

export function updateProfile(data: StudentProfileUpdate): Promise<StudentProfile> {
  return json("/profile", {
    method: "PUT",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

export function getLearningObservations(): Promise<LearningObservationsResponse> {
  return json("/profile/learning-observations")
}

/* ---------- Student discovery ---------- */
export function getCuriosityCards(): Promise<CuriosityCard[]> {
  return json("/curiosity")
}

export function getHumanValuesScenarios(): Promise<HumanValuesScenario[]> {
  return json("/human-values/scenarios")
}

export function saveActivityAttempt(data: {
  activity_type: string
  activity_key: string
  response_data?: Record<string, unknown>
  score?: number | null
  completed: boolean
  reflection?: string | null
}): Promise<ActivityAttempt> {
  return json("/activity-attempts", {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

export function getActivityAttempts(): Promise<ActivityAttempt[]> {
  return json("/activity-attempts")
}

export function discussHumanValues(data: {
  scenario_id: string
  response: string
  history?: Array<{ role: string; content: string }>
}): Promise<{ message: string; question: string | null; teaching_approach: string; feedback: string | null }> {
  return json("/human-values/discuss", {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

export function getMyAchievements(): Promise<MyAchievementsOut> {
  return json("/achievements/my")
}

export function getRewardSummary(): Promise<RewardSummaryOut> {
  return json("/rewards/summary")
}

/* ---------- Mapping ---------- */
export function getMapActivities(): Promise<MapActivitiesResponse> {
  return json("/mapping/activities")
}

export function submitMapAttempt(data: {
  activity_id: string
  selected_region?: string | null
  selected_coordinate?: { lat: number; lng: number } | null
  hints_used: number
  completed?: boolean
}): Promise<MapAttemptOut> {
  return json("/mapping/attempts", {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

export function getMapAttempts(): Promise<MapAttemptOut[]> {
  return json("/mapping/attempts")
}

export function getMapProgress(): Promise<MapCompetencyProgress> {
  return json("/mapping/progress")
}
