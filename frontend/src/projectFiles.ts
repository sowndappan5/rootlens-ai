export type ProjectFileKind = "source" | "log or trace" | "project context";

export type ProjectFileCandidate = {
  file: File;
  path: string;
  kind: ProjectFileKind;
};

export type ProjectFileDiscovery = {
  rootName: string;
  candidates: ProjectFileCandidate[];
  totalCandidates: number;
  ignoredCount: number;
  omittedCount: number;
  unscannedCount: number;
};

const MAX_INPUT_FILES = 20_000;
const MAX_REVIEW_FILES = 500;

const IGNORED_DIRECTORIES = new Set([
  ".git", ".hg", ".svn", ".idea", ".vscode", ".venv", "venv",
  "node_modules", "vendor", "dist", "build", "target", "coverage",
  "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
  ".next", ".nuxt", ".output", ".cache", ".terraform", "site-packages",
]);

const SENSITIVE_DIRECTORIES = new Set([
  ".aws", ".azure", ".gnupg", ".kube", ".ssh", "certificates", "credentials",
  "private", "secrets",
]);

const SOURCE_EXTENSIONS = new Set([
  ".c", ".cc", ".cpp", ".cs", ".css", ".ex", ".exs", ".fs", ".go", ".h",
  ".dart", ".gradle", ".groovy", ".hpp", ".html", ".java", ".js", ".jsx",
  ".kt", ".kts", ".lua", ".m", ".mm", ".mjs", ".cjs", ".php", ".pl", ".pm",
  ".py", ".pyi", ".r", ".rb", ".rs", ".scala", ".sh", ".sql", ".swift",
  ".ts", ".tsx", ".vue", ".svelte",
]);

const LOG_EXTENSIONS = new Set([".err", ".jsonl", ".log", ".ndjson", ".out", ".stacktrace", ".trace"]);
const PROJECT_CONTEXT_FILES = new Set([
  "cargo.toml", "composer.json", "dockerfile", "go.mod", "makefile",
  "package.json", "pom.xml", "pyproject.toml", "readme.md", "requirements.txt",
]);
const SENSITIVE_FILES = new Set([
  ".dockerconfigjson", ".git-credentials", ".netrc", ".npmrc", ".pypirc",
  "id_dsa", "id_ed25519", "id_ecdsa", "id_rsa",
]);
const SENSITIVE_EXTENSIONS = new Set([".cer", ".crt", ".der", ".jks", ".key", ".keystore", ".p12", ".pem", ".pfx", ".ppk"]);
const SENSITIVE_NAME = /(^|[._-])(credential|credentials|secret|secrets|token|tokens)([._-]|$)/i;
const LOG_OR_TRACE_NAME = /(^|[./_-])(error|errors|exception|exceptions|log|logs|stacktrace|trace|traces)([./_-]|$)/i;

function extensionOf(name: string): string {
  const dot = name.lastIndexOf(".");
  return dot > 0 ? name.slice(dot).toLowerCase() : "";
}

function isSensitivePath(parts: string[]): boolean {
  return parts.some((part, index) => {
    const lower = part.toLowerCase();
    return (
      IGNORED_DIRECTORIES.has(lower) ||
      SENSITIVE_DIRECTORIES.has(lower) ||
      (index === parts.length - 1 && (
        lower.startsWith(".env") ||
        SENSITIVE_FILES.has(lower) ||
        SENSITIVE_NAME.test(lower) ||
        SENSITIVE_EXTENSIONS.has(extensionOf(lower))
      ))
    );
  });
}

function classifyFile(path: string, basename: string): ProjectFileKind | null {
  const lowerName = basename.toLowerCase();
  const extension = extensionOf(lowerName);
  if (SOURCE_EXTENSIONS.has(extension)) return "source";
  if (LOG_EXTENSIONS.has(extension)) return "log or trace";
  if (extension === ".txt" && LOG_OR_TRACE_NAME.test(lowerName)) return "log or trace";
  if (PROJECT_CONTEXT_FILES.has(lowerName)) return "project context";
  if (LOG_OR_TRACE_NAME.test(path)) return "log or trace";
  return null;
}

export function discoverProjectFiles(files: File[]): ProjectFileDiscovery {
  const rootName = files[0]?.webkitRelativePath.split("/")[0] || "";
  const candidates: ProjectFileCandidate[] = [];
  let ignoredCount = 0;
  const scanLimit = Math.min(files.length, MAX_INPUT_FILES);

  for (const file of files.slice(0, scanLimit)) {
    const path = file.webkitRelativePath.replace(/\\/g, "/");
    const parts = path.split("/").filter(Boolean);
    if (!path || parts.length < 2 || parts.some((part) => part === "." || part === "..") || isSensitivePath(parts)) {
      ignoredCount += 1;
      continue;
    }

    const kind = classifyFile(path, parts[parts.length - 1]);
    if (!kind) {
      ignoredCount += 1;
      continue;
    }
    candidates.push({ file, path: parts.join("/"), kind });
  }

  candidates.sort((left, right) => left.path.localeCompare(right.path));
  const totalCandidates = candidates.length;
  return {
    rootName,
    candidates: candidates.slice(0, MAX_REVIEW_FILES),
    totalCandidates,
    ignoredCount,
    omittedCount: Math.max(0, totalCandidates - MAX_REVIEW_FILES),
    unscannedCount: files.length - scanLimit,
  };
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
