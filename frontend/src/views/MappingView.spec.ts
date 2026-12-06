// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils"
import { beforeEach, describe, expect, it, vi } from "vitest"

vi.hoisted(() => {
  if (typeof SVGElement !== "undefined" && !("createSVGRect" in SVGElement.prototype)) {
    Object.defineProperty(SVGElement.prototype, "createSVGRect", {
      value: () => ({}),
      configurable: true,
    })
  }
})

import MappingView from "./MappingView.vue"

const mockActivitiesResponse = {
  activities: [
    {
      id: "india-karnataka-region",
      title: "Locate Karnataka",
      competency: "Indian States & Regions",
      grade_level: "Grade 5",
      map_asset: "/maps/india-adm1.geojson",
      activity_type: "find_region",
      learning_objective: "Identify Karnataka on the map of India.",
      instructions: "Can you locate Karnataka on the map of India?",
      target_location: {
        name: "Karnataka",
        aliases: ["Karnataka"],
        feature_property: "shapeName",
      },
      hints: [
        "Broad clue: southern India along the western coast.",
        "Directional clue: southwest of Telangana.",
        "Adjacent clue: borders Kerala and Maharashtra.",
      ],
      feedback: {
        correct: "Well done! You located Karnataka.",
        incorrect: "That region is not Karnataka.",
      },
      difficulty: "easy",
    },
  ],
  attribution: {
    source: "DataMeet India community via geoBoundaries (gbOpen IND ADM1)",
    release_year: "2011",
    license: "Creative Commons Attribution 2.5 India (CC BY 2.5 IN)",
    teacher_verification_note: "Verify map representation with a teacher.",
  },
}

const sampleGeojson = {
  type: "FeatureCollection",
  features: [
    {
      type: "Feature",
      properties: { shapeName: "Karnataka" },
      geometry: {
        type: "Polygon",
        coordinates: [[[74.0, 12.0], [78.0, 12.0], [78.0, 18.0], [74.0, 18.0], [74.0, 12.0]]],
      },
    },
    {
      type: "Feature",
      properties: { shapeName: "Kerala" },
      geometry: {
        type: "Polygon",
        coordinates: [[[75.0, 8.0], [77.5, 8.0], [77.5, 12.0], [75.0, 12.0], [75.0, 8.0]]],
      },
    },
  ],
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

describe("MappingView", () => {
  beforeEach(() => {
    localStorage.setItem("pt_token", "signed.jwt.token")
    vi.restoreAllMocks()
  })

  it("renders map, reveals progressive hints, and evaluates region selections", async () => {
    const initialProgress = {
      total_activities: 1,
      completed_activities: 0,
      total_attempts: 0,
      correct_attempts: 0,
      completed_activity_ids: [],
      competencies: { "Indian States & Regions": { total: 1, completed: 0 } },
    }
    const updatedProgress = {
      total_activities: 1,
      completed_activities: 1,
      total_attempts: 2,
      correct_attempts: 1,
      completed_activity_ids: ["india-karnataka-region"],
      competencies: { "Indian States & Regions": { total: 1, completed: 1 } },
    }

    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input)
      if (url === "/api/mapping/activities") return jsonResponse(mockActivitiesResponse)
      if (url === "/api/mapping/progress") {
        const postCalls = fetchMock.mock.calls.filter(([u]) => String(u) === "/api/mapping/attempts")
        return jsonResponse(postCalls.length >= 2 ? updatedProgress : initialProgress)
      }
      if (url === "/api/mapping/attempts" && (!init?.method || init.method === "GET")) {
        return jsonResponse([])
      }
      if (url === "/maps/india-adm1.geojson") return jsonResponse(sampleGeojson)
      if (url === "/api/mapping/attempts" && init?.method === "POST") {
        const payload = JSON.parse(String(init.body))
        const isCorrect = payload.selected_region === "Karnataka"
        return jsonResponse(
          {
            id: isCorrect ? 2 : 1,
            user_id: 1,
            activity_type: "find_region",
            activity_key: "india-karnataka-region",
            selected_region: payload.selected_region,
            selected_coordinate: null,
            hints_used: payload.hints_used,
            is_correct: isCorrect,
            completed: isCorrect,
            score: isCorrect ? 0.85 : 0.0,
            distance_km: null,
            feedback: isCorrect ? "Well done! You located Karnataka." : "That region is not Karnataka.",
            created_at: "2026-12-04T10:00:00Z",
          },
          201,
        )
      }
      return jsonResponse({}, 404)
    })

    const wrapper = mount(MappingView)
    await flushPromises()

    expect(wrapper.text()).toContain("Locate Karnataka")
    expect(wrapper.text()).toContain("Can you locate Karnataka on the map of India?")
    expect(wrapper.find('[aria-label="Interactive geographical map"]').exists()).toBe(true)
    expect(wrapper.text()).toContain("0 of 1 completed")

    // Request Hint 1
    const hintButton = wrapper.findAll("button").find((b) => b.text().includes("Show hint"))
    expect(hintButton).toBeTruthy()
    await hintButton!.trigger("click")
    expect(wrapper.text()).toContain("Hint 1:")
    expect(wrapper.text()).toContain("southern India along the western coast")

    // Trigger incorrect region selection from InteractiveMap
    const mapComp = wrapper.findComponent({ name: "InteractiveMap" })
    mapComp.vm.$emit("select-region", "Kerala")
    await flushPromises()
    expect(wrapper.text()).toContain("Keep trying")
    expect(wrapper.text()).toContain("That region is not Karnataka.")

    // Trigger correct region selection
    mapComp.vm.$emit("select-region", "Karnataka")
    await flushPromises()
    expect(wrapper.text()).toContain("Correct!")
    expect(wrapper.text()).toContain("Well done! You located Karnataka.")
    expect(wrapper.text()).toContain("Score: 85%")
    expect(wrapper.text()).toContain("1 of 1 completed")
  })
})
