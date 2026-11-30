// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest"
import { listCourses } from "./api"

describe("API URL construction", () => {
  afterEach(() => {
    vi.restoreAllMocks()
    vi.unstubAllEnvs()
  })

  it("adds the API prefix only once with all supported base URL formats", async () => {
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
    vi.stubEnv("VITE_API_URL", "http://localhost:8000/api/")
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    )
    await listCourses()

    expect(fetchMock.mock.calls.map(([url]) => String(url))).toEqual([
      "/api/courses",
      "http://localhost:8000/api/courses",
      "http://localhost:8000/api/courses",
    ])
  })
})
