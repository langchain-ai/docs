// :remove-start:
import { copyFileSync, unlinkSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const sampleDir = dirname(fileURLToPath(import.meta.url));
const fixturesDir = resolve(sampleDir, "fixtures/multimodal");
const fixtureVideo = resolve(fixturesDir, "video.mp4");
if (!fixtureVideo.startsWith(fixturesDir)) {
  throw new Error(`fixture path escapes fixtures dir: ${fixtureVideo}`);
}

const cwd = resolve(process.cwd());
const videoPath = resolve(cwd, "video.mp4");
if (!videoPath.startsWith(cwd)) {
  throw new Error(`video path escapes cwd: ${videoPath}`);
}
copyFileSync(fixtureVideo, videoPath);
// :remove-end:

// :snippet-start: messages-multimodal-video-js
// :codegroup-tab: Video input
import { readFileSync } from "node:fs";

import { HumanMessage } from "langchain";

// From base64 data
const message = new HumanMessage({
  contentBlocks: [
    { type: "text", text: "Describe the content of this video." },
    {
      type: "video",
      mimeType: "video/mp4",
      data: readFileSync("./video.mp4").toString("base64"),
    },
  ],
});

// From provider-managed File ID
const fileIdMessage = new HumanMessage({
  contentBlocks: [
    { type: "text", text: "Describe the content of this video." },
    { type: "video", fileId: "file-abc123" },
  ],
});
// :snippet-end:

// :remove-start:
import { ChatGoogleGenerativeAI } from "@langchain/google-genai";

function asText(content: unknown): string {
  if (typeof content === "string") return content;
  if (Array.isArray(content)) {
    return content
      .map((part) => {
        if (typeof part === "string") return part;
        if (part && typeof part === "object" && "text" in part) {
          return String((part as { text: unknown }).text);
        }
        return "";
      })
      .join("");
  }
  return String(content ?? "");
}

const videoBlock = message.contentBlocks.find((b) => b.type === "video");
if (!videoBlock || videoBlock.type !== "video") {
  throw new Error("expected a video content block");
}
if (videoBlock.mimeType !== "video/mp4") {
  throw new Error(`expected mimeType video/mp4, got ${videoBlock.mimeType}`);
}
if (!videoBlock.data) {
  throw new Error("expected base64 data on video block");
}

const fileIdBlock = fileIdMessage.contentBlocks.find((b) => b.type === "video");
if (!fileIdBlock || fileIdBlock.type !== "video") {
  throw new Error("expected a video fileId content block");
}
if (fileIdBlock.fileId !== "file-abc123") {
  throw new Error(`expected fileId file-abc123, got ${fileIdBlock.fileId}`);
}

if (!process.env.GOOGLE_API_KEY && !process.env.GOOGLE_GENAI_API_KEY) {
  throw new Error("GOOGLE_API_KEY is required");
}

// OpenAI chat models do not accept video inputs; Gemini does.
const model = new ChatGoogleGenerativeAI({ model: "gemini-2.5-flash" });
const response = await model.invoke([
  new HumanMessage({
    contentBlocks: [
      {
        type: "text",
        text: "What is the dominant color in this video? Reply with one word.",
      },
      {
        type: "video",
        mimeType: "video/mp4",
        data: readFileSync("./video.mp4").toString("base64"),
      },
    ],
  }),
]);
const text = asText(response.content).toLowerCase();
if (!text.includes("red")) {
  throw new Error(`expected response to mention red, got: ${text}`);
}

unlinkSync(videoPath);
console.log("✓ messages-multimodal-video model saw red video:", text.trim());
// :remove-end:
