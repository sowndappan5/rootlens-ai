import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import ts from "typescript";

const source = await readFile(new URL("../src/projectFiles.ts", import.meta.url), "utf8");
const compiled = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2020 },
}).outputText;
const { discoverProjectFiles, formatFileSize } = await import(
  `data:text/javascript;base64,${Buffer.from(compiled).toString("base64")}`
);

function file(path, size = 10) {
  return { webkitRelativePath: path, size };
}

test("discovers relevant files and excludes sensitive or generated paths", () => {
  const result = discoverProjectFiles([
    file("shop/src/server.py"),
    file("shop/logs/api-error.log"),
    file("shop/logs/structured.json"),
    file("shop/errors/stacktrace.txt"),
    file("shop/package.json"),
    file("shop/.env"),
    file("shop/.env.example"),
    file("shop/secrets/credentials.json"),
    file("shop/keys/signing.pem"),
    file("shop/node_modules/library/index.js"),
    file("shop/.git/config"),
    file("shop/image.png"),
    file("shop/src/../outside.ts"),
  ]);

  assert.equal(result.rootName, "shop");
  assert.deepEqual(result.candidates.map((candidate) => candidate.path), [
    "shop/errors/stacktrace.txt",
    "shop/logs/api-error.log",
    "shop/logs/structured.json",
    "shop/package.json",
    "shop/src/server.py",
  ]);
  assert.equal(result.ignoredCount, 8);
});

test("limits the review list and reports candidates omitted from approval", () => {
  const files = Array.from({ length: 501 }, (_, index) => file(`repo/src/file-${index}.ts`));
  const result = discoverProjectFiles(files);
  assert.equal(result.candidates.length, 500);
  assert.equal(result.totalCandidates, 501);
  assert.equal(result.omittedCount, 1);
});

test("reports files beyond the bounded folder scan instead of silently ignoring them", () => {
  const files = Array.from({ length: 20_001 }, (_, index) => file(`repo/assets/file-${index}.bin`));
  const result = discoverProjectFiles(files);
  assert.equal(result.unscannedCount, 1);
});

test("formats file sizes for the review list", () => {
  assert.equal(formatFileSize(512), "512 B");
  assert.equal(formatFileSize(1536), "1.5 KB");
});
