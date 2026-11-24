const TOKEN_KEY = "pt_token"

export function getToken(): string | null {
  if (typeof localStorage === "undefined") return null
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string | null) {
  if (typeof localStorage === "undefined") return
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

async function request(path: string, init: RequestInit = {}): Promise<Response> {
  const base = import.meta.env.VITE_API_URL ?? ""
  const url = base ? `${base}${path}` : `/api${path}`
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
    const detail = await res.text().catch(() => "")
    throw new Error(detail || `Request failed with status ${res.status}`)
  }
  if (res.status === 204 || res.headers.get("content-length") === "0") {
    return undefined as unknown as T
  }
  return (await res.json()) as T
}

/* ---------- Courses ---------- */
export async function listCourses(): Promise<any[]> {
  return json("/api/courses")
}

export async function createCourse(data: { title: string; description?: string }) {
  return json("/api/courses", {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

export async function getCourse(id: number) {
  return json(`/api/courses/${id}`)
}

/* ---------- Concepts ---------- */
export async function listConcepts(courseId: number): Promise<any[]> {
  return json(`/api/courses/${courseId}/concepts`)
}

export async function createConcept(
  courseId: number,
  data: {
    slug: string
    name: string
    description?: string
    difficulty?: number
    order_index?: number
  }
) {
  return json(`/api/courses/${courseId}/concepts`, {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

/* ---------- Mastery ---------- */
export async function getMastery(courseId?: number): Promise<any[]> {
  const qs = courseId ? `?course_id=${courseId}` : ""
  return json(`/api/mastery${qs}`)
}

/* ---------- Chat ---------- */
export async function createChatSession(courseId: number): Promise<any> {
  return json("/api/chat/sessions", {
    method: "POST",
    body: JSON.stringify({ course_id: courseId }),
    headers: { "Content-Type": "application/json" },
  })
}

export async function listChatMessages(sessionId: number): Promise<any[]> {
  return json(`/api/chat/sessions/${sessionId}/messages`)
}

export async function createChatMessage(
  sessionId: number,
  data: { role: string; content: string; citations?: any[] }
): Promise<any> {
  return json(`/api/chat/sessions/${sessionId}/messages`, {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}
