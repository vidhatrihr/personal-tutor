// @vitest-environment jsdom
import { mount } from "@vue/test-utils"
import { describe, expect, it } from "vitest"
import ChatMessage from "./ChatMessage.vue"

describe("ChatMessage", () => {
  it("renders uploaded image indicator and vision subject metadata on user messages", () => {
    const wrapper = mount(ChatMessage, {
      props: {
        message: {
          id: 1,
          role: "user",
          content: "[Uploaded image] Please check my math steps",
          response_metadata: {
            has_image: true,
            vision_analysis: {
              image_description: "Handwritten division steps",
              visible_text: "84 / 4",
              detected_subject: "Mathematics",
              possible_topic: "Division",
              observations: ["Subtracted 20"],
              uncertainty: "Bottom line is slightly faded",
            },
          },
          created_at: "2026-12-04T10:00:00Z",
        },
      },
    })

    expect(wrapper.text()).toContain("Image uploaded")
    expect(wrapper.text()).toContain("Mathematics")
    expect(wrapper.text()).toContain("Bottom line is slightly faded")
  })
})
