// @vitest-environment jsdom
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils"
import { beforeEach, describe, expect, it, vi } from "vitest"
import ProfileView from "./ProfileView.vue"

const profile = {
  username: "learner",
  preferred_language: "en",
  grade_level: "Grade 4",
  age_band: "9-10",
  curriculum_board: "CBSE",
  interests: ["space"],
  learning_goals: ["fractions"],
  accessibility_preferences: { captions: true },
}
const mastery = [
  {
    concept_id: 1,
    concept_name: "Division with remainders",
    score: 0.36,
    attempts: 4,
    correct: 1,
    classification: "weak",
  },
  {
    concept_id: 2,
    concept_name: "Equivalent fractions",
    score: 0.6,
    attempts: 3,
    correct: 2,
    classification: "developing",
  },
  {
    concept_id: 3,
    concept_name: "Multiplication facts",
    score: 0.9,
    attempts: 5,
    correct: 5,
    classification: "strong",
  },
]

function response(body: unknown) {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  })
}

describe("profile view", () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it("loads profile and mastery progress and saves edits", async () => {
    localStorage.setItem("pt_token", "signed.jwt.token")
    const fetchMock = vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(response(profile))
      .mockResolvedValueOnce(response(mastery))
      .mockResolvedValueOnce(response({ ...profile, grade_level: "Grade 5", age_band: "10-11" }))

    const wrapper = mount(ProfileView, {
      global: { stubs: { RouterLink: RouterLinkStub } },
    })
    await flushPromises()

    expect((wrapper.get("#username").element as HTMLInputElement).value).toBe("learner")
    expect((wrapper.get("#grade-level").element as HTMLInputElement).value).toBe("Grade 4")
    expect((wrapper.get("#curriculum-board").element as HTMLInputElement).value).toBe("CBSE")
    expect(wrapper.find("#accessibility-preferences").exists()).toBe(false)
    expect(wrapper.text()).toContain("Areas to improve")
    expect(wrapper.text()).toContain("Division with remainders")
    expect(wrapper.text()).toContain("Equivalent fractions")
    expect(wrapper.text()).toContain("Needs practice")
    expect(wrapper.text()).toContain("36% mastery")
    expect(wrapper.text()).toContain("Doing well")
    expect(wrapper.text()).toContain("Multiplication facts")
    expect(wrapper.text()).toContain("2")

    await wrapper.get("#grade-level").setValue("Grade 5")
    await wrapper.get("#age-band").setValue("10-11")
    await wrapper.get("form").trigger("submit")
    await flushPromises()

    expect(fetchMock).toHaveBeenNthCalledWith(
      3,
      "/api/profile",
      expect.objectContaining({
        method: "PUT",
        headers: expect.objectContaining({ Authorization: "Bearer signed.jwt.token" }),
      }),
    )
    expect(JSON.parse(fetchMock.mock.calls[2][1]?.body as string)).toMatchObject({
      grade_level: "Grade 5",
      age_band: "10-11",
    })
    expect(JSON.parse(fetchMock.mock.calls[2][1]?.body as string)).not.toHaveProperty("accessibility_preferences")
    expect(wrapper.get('[role="status"]').text()).toBe("Profile saved.")
  })
})
