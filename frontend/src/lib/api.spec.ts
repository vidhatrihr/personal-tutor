// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest"
import { deleteChatSession, listCourses, renameChatSession } from "./api"

describe("API URL construction", () => {
  afterEach(() => {
    vi.restoreAllMocks()
    vi.unstubAllEnvs()
  })

  it("uses the same-origin Vite proxy in development, even when an API URL is configured", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    )

    vi.stubEnv("VITE_API_URL", "")
    await listCourses()
    vi.stubEnv("VITE_API_URL", "http://localhost:8000")
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    )
    await listCourses()

    expect(fetchMock.mock.calls.map(([url]) => String(url))).toEqual([
      "/api/courses",
      "/api/courses",
    ])
  })

  it("renames and archives a conversation through the session API", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(new Response(JSON.stringify({ id: 8, title: "Science chat" }), { status: 200 }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }))

    await renameChatSession(8, "Science chat")
    await deleteChatSession(8)

    expect(fetchMock.mock.calls.map(([url, init]) => [String(url), init?.method])).toEqual([
      ["/api/chat/sessions/8", "PATCH"],
      ["/api/chat/sessions/8", "DELETE"],
    ])
    expect(JSON.parse(String(fetchMock.mock.calls[0][1]?.body))).toEqual({ title: "Science chat" })
  })
})
