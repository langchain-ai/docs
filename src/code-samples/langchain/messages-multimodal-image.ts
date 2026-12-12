// :remove-start:
import { copyFileSync, unlinkSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { ChatOpenAI } from "@langchain/openai";

const sampleDir = dirname(fileURLToPath(import.meta.url));
const fixturesDir = resolve(sampleDir, "fixtures/multimodal");
const fixtureImage = resolve(fixturesDir, "image.jpg");
if (!fixtureImage.startsWith(fixturesDir)) {
  throw new Error(`fixture path escapes fixtures dir: ${fixtureImage}`);
}

const cwd = resolve(process.cwd());
const imagePath = resolve(cwd, "image.jpg");
if (!imagePath.startsWith(cwd)) {
  throw new Error(`image path escapes cwd: ${imagePath}`);
}
copyFileSync(fixtureImage, imagePath);
// :remove-end:

// :snippet-start: messages-multimodal-image-js
// :codegroup-tab: Image input
import { readFileSync } from "node:fs";

import { HumanMessage } from "langchain";

// From URL
const urlMessage = new HumanMessage({
  contentBlocks: [
    { type: "text", text: "Describe the content of this image." },
    {
      type: "image",
      url: "https://example.com/path/to/image.jpg",
    },
  ],
});

// From base64 data
const base64Message = new HumanMessage({
  contentBlocks: [
    { type: "text", text: "Describe the content of this image." },
    {
      type: "image",
      mimeType: "image/jpeg",
      data: readFileSync("./image.jpg").toString("base64"),
    },
  ],
});

// From provider-managed File ID
const fileIdMessage = new HumanMessage({
  contentBlocks: [
    { type: "text", text: "Describe the content of this image." },
    { type: "image", fileId: "file-abc123" },
  ],
});
// :snippet-end:

// :remove-start:
try {
  function assertImageBlock(
    message: HumanMessage,
    expected: {
      url?: string;
      fileId?: string;
      mimeType?: string;
      hasData?: boolean;
    },
  ) {
    const block = message.contentBlocks.find((b) => b.type === "image");
    if (!block || block.type !== "image") {
      throw new Error("expected an image content block");
    }
    if (expected.url !== undefined && block.url !== expected.url) {
      throw new Error(`expected url ${expected.url}, got ${block.url}`);
    }
    if (expected.fileId !== undefined && block.fileId !== expected.fileId) {
      throw new Error(`expected fileId ${expected.fileId}, got ${block.fileId}`);
    }
    if (expected.mimeType !== undefined && block.mimeType !== expected.mimeType) {
      throw new Error(
        `expected mimeType ${expected.mimeType}, got ${block.mimeType}`,
      );
    }
    if (expected.hasData && !block.data) {
      throw new Error("expected base64 data on image block");
    }
  }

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

  assertImageBlock(urlMessage, {
    url: "https://example.com/path/to/image.jpg",
  });
  assertImageBlock(base64Message, {
    mimeType: "image/jpeg",
    hasData: true,
  });
  assertImageBlock(fileIdMessage, { fileId: "file-abc123" });

  if (!process.env.OPENAI_API_KEY) {
    throw new Error("OPENAI_API_KEY is required");
  }

  const model = new ChatOpenAI({ model: "gpt-6.1-sol" });
  const response = await model.invoke([
    new HumanMessage({
      contentBlocks: [
        {
          type: "text",
          text: "What is the dominant color in this image? Reply with one word.",
        },
        {
          type: "image",
          mimeType: "image/jpeg",
          data: readFileSync("./image.jpg").toString("base64"),
        },
      ],
    }),
  ]);
  const text = asText(response.content).toLowerCase();
  if (!text.includes("red")) {
    throw new Error(`expected response to mention red, got: ${text}`);
  }

  console.log("✓ messages-multimodal-image model saw red image:", text.trim());
} finally {
  unlinkSync(imagePath);
}
// :remove-end:
