// Runs the project's virtualenv Python, so npm scripts work without activating it first (Windows, macOS, Linux).
const { spawnSync } = require("child_process");
const fs = require("fs"), path = require("path");
const root = path.resolve(__dirname, "..");
const python = path.join(root, ".venv", ...(process.platform === "win32" ? ["Scripts", "python.exe"] : ["bin", "python"]));
if (!fs.existsSync(python)) { console.error("No .venv found. Run once: npm run setup"); process.exit(1); }
const r = spawnSync(python, process.argv.slice(2), { cwd: root, stdio: "inherit" });
process.exit(r.status === null ? 1 : r.status);
