// @vitest-environment jsdom
import { mount } from "@vue/test-utils"
import { describe, expect, it } from "vitest"
import ChatInput from "./ChatInput.vue"

function setInputFiles(input: HTMLInputElement, file: File) {
  Object.defineProperty(input, "files", {
    value: [file],
    configurable: true,
  })
}

describe("ChatInput", () => {
  it("shows image preview, removes selected image, and validates unsupported files", async () => {
    const wrapper = mount(ChatInput)
    const fileInput = wrapper.get('input[type="file"]').element as HTMLInputElement

    const badFile = new File(["<svg></svg>"], "diagram.svg", { type: "image/svg+xml" })
    setInputFiles(fileInput, badFile)
    await wrapper.get('input[type="file"]').trigger("change")
    expect(wrapper.get('[role="alert"]').text()).toContain("JPEG, PNG, or WebP")

    const validFile = new File([new Uint8Array([137, 80, 78, 71])], "division.png", {
      type: "image/png",
    })
    setInputFiles(fileInput, validFile)
    await wrapper.get('input[type="file"]').trigger("change")

    expect(wrapper.text()).toContain("division.png")
    expect(wrapper.text()).toContain("Ready to analyze")

    await wrapper.get('button[aria-label="Remove selected image"]').trigger("click")
    expect(wrapper.text()).not.toContain("division.png")
  })

  it("emits send-image with optional note and shows upload progress", async () => {
    const wrapper = mount(ChatInput, {
      props: {
        uploading: true,
        uploadProgress: 65,
      },
    })
    expect(wrapper.get('[role="status"]').text()).toContain("65%")

    await wrapper.setProps({ uploading: false, uploadProgress: 0 })
    const fileInput = wrapper.get('input[type="file"]').element as HTMLInputElement
    const validFile = new File([new Uint8Array([1, 2, 3])], "homework.jpg", {
      type: "image/jpeg",
    })
    setInputFiles(fileInput, validFile)
    await wrapper.get('input[type="file"]').trigger("change")
    await wrapper.get("textarea").setValue("Check my steps")
    await wrapper.get("form").trigger("submit")

    const emitted = wrapper.emitted("send-image")
    expect(emitted).toBeTruthy()
    expect(emitted![0][0]).toEqual({ file: validFile, message: "Check my steps" })
  })
})
