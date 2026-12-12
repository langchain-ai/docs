// :remove-start:
import { copyFileSync, unlinkSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { ChatOpenAI } from "@langchain/openai";

const sampleDir = dirname(fileURLToPath(import.meta.url));
const fixturesDir = resolve(sampleDir, "fixtures/multimodal");
const fixturePdf = resolve(fixturesDir, "document.pdf");
if (!fixturePdf.startsWith(fixturesDir)) {
  throw new Error(`fixture path escapes fixtures dir: ${fixturePdf}`);
}

const cwd = resolve(process.cwd());
const pdfPath = resolve(cwd, "document.pdf");
if (!pdfPath.startsWith(cwd)) {
  throw new Error(`pdf path escapes cwd: ${pdfPath}`);
}
copyFileSync(fixturePdf, pdfPath);
// :remove-end:

// :snippet-start: messages-multimodal-pdf-js
// :codegroup-tab: PDF document input
import { readFileSync } from "node:fs";

import { HumanMessage } from "langchain";

// From URL
const urlMessage = new HumanMessage({
  contentBlocks: [
    { type: "text", text: "Describe the content of this document." },
    {
      type: "file",
      url: "https://example.com/path/to/document.pdf",
      mimeType: "application/pdf",
    },
  ],
});

// From base64 data
const base64Message = new HumanMessage({
  contentBlocks: [
    { type: "text", text: "Describe the content of this document." },
    {
      type: "file",
      data: readFileSync("./document.pdf").toString("base64"),
      mimeType: "application/pdf",
      metadata: { filename: "document.pdf" },
    },
  ],
});

// From provider-managed File ID
const fileIdMessage = new HumanMessage({
  contentBlocks: [
    { type: "text", text: "Describe the content of this document." },
    { type: "file", fileId: "file-abc123" },
  ],
});
// :snippet-end:

// :remove-start:
try {
  function assertFileBlock(
    message: HumanMessage,
    expected: {
      url?: string;
      fileId?: string;
      mimeType?: string;
      hasData?: boolean;
      filename?: string;
    },
  ) {
    const block = message.contentBlocks.find((b) => b.type === "file");
    if (!block || block.type !== "file") {
      throw new Error("expected a file content block");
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
      throw new Error("expected base64 data on file block");
    }
    if (
      expected.filename !== undefined &&
      block.metadata?.filename !== expected.filename
    ) {
      throw new Error(
        `expected metadata.filename ${expected.filename}, got ${block.metadata?.filename}`,
      );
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

  assertFileBlock(urlMessage, {
    url: "https://example.com/path/to/document.pdf",
    mimeType: "application/pdf",
  });
  assertFileBlock(base64Message, {
    mimeType: "application/pdf",
    hasData: true,
    filename: "document.pdf",
  });
  assertFileBlock(fileIdMessage, { fileId: "file-abc123" });

  if (!process.env.OPENAI_API_KEY) {
    throw new Error("OPENAI_API_KEY is required");
  }

  const model = new ChatOpenAI({ model: "gpt-6.1-sol" });
  const response = await model.invoke([
    new HumanMessage({
      contentBlocks: [
        {
          type: "text",
          text: "What secret code is written in this PDF? Reply with only the code word.",
        },
        {
          type: "file",
          data: readFileSync("./document.pdf").toString("base64"),
          mimeType: "application/pdf",
          metadata: { filename: "document.pdf" },
        },
      ],
    }),
  ]);
  const text = asText(response.content).toLowerCase();
  if (!text.includes("pineapple")) {
    throw new Error(`expected response to mention pineapple, got: ${text}`);
  }

  console.log("✓ messages-multimodal-pdf model read pineapple:", text.trim());
} finally {
  unlinkSync(pdfPath);
}
// :remove-end:
