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
