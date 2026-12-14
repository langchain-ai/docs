// :remove-start:
import { copyFileSync, unlinkSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { ChatOpenAI } from "@langchain/openai";

const sampleDir = dirname(fileURLToPath(import.meta.url));
const fixturesDir = resolve(sampleDir, "fixtures/multimodal");
const fixtureAudio = resolve(fixturesDir, "audio.wav");
if (!fixtureAudio.startsWith(fixturesDir)) {
  throw new Error(`fixture path escapes fixtures dir: ${fixtureAudio}`);
}

const cwd = resolve(process.cwd());
const audioPath = resolve(cwd, "audio.wav");
if (!audioPath.startsWith(cwd)) {
  throw new Error(`audio path escapes cwd: ${audioPath}`);
}
copyFileSync(fixtureAudio, audioPath);
// :remove-end:

// :snippet-start: messages-multimodal-audio-js
// :codegroup-tab: Audio input
import { readFileSync } from "node:fs";

import { HumanMessage } from "langchain";

// From base64 data
const message = new HumanMessage({
  contentBlocks: [
    { type: "text", text: "Describe the content of this audio." },
    {
      type: "audio",
      mimeType: "audio/wav",
      data: readFileSync("./audio.wav").toString("base64"),
    },
  ],
});

// From provider-managed File ID
const fileIdMessage = new HumanMessage({
  contentBlocks: [
    { type: "text", text: "Describe the content of this audio." },
    { type: "audio", fileId: "file-abc123" },
  ],
});
// :snippet-end:

// :remove-start:
try {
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

  const audioBlock = message.contentBlocks.find((b) => b.type === "audio");
  if (!audioBlock || audioBlock.type !== "audio") {
    throw new Error("expected an audio content block");
  }
  if (audioBlock.mimeType !== "audio/wav") {
    throw new Error(`expected mimeType audio/wav, got ${audioBlock.mimeType}`);
  }
  if (!audioBlock.data) {
    throw new Error("expected base64 data on audio block");
  }

  const fileIdBlock = fileIdMessage.contentBlocks.find((b) => b.type === "audio");
  if (!fileIdBlock || fileIdBlock.type !== "audio") {
    throw new Error("expected an audio fileId content block");
  }
  if (fileIdBlock.fileId !== "file-abc123") {
    throw new Error(`expected fileId file-abc123, got ${fileIdBlock.fileId}`);
  }

  if (!process.env.OPENAI_API_KEY) {
    throw new Error("OPENAI_API_KEY is required");
  }

  const model = new ChatOpenAI({
    model: "gpt-audio-1.5",
    modalities: ["text"],
  });
  const response = await model.invoke([
    new HumanMessage({
      contentBlocks: [
        {
          type: "text",
          text: "What secret code is spoken in this audio? Reply with only the code word.",
        },
        {
          type: "audio",
          mimeType: "audio/wav",
          data: readFileSync("./audio.wav").toString("base64"),
        },
      ],
    }),
  ]);
  const text = asText(response.content).toLowerCase();
  if (!text.includes("pineapple")) {
    throw new Error(`expected response to mention pineapple, got: ${text}`);
  }

  console.log("✓ messages-multimodal-audio model heard pineapple:", text.trim());
} finally {
  unlinkSync(audioPath);
}
// :remove-end:
