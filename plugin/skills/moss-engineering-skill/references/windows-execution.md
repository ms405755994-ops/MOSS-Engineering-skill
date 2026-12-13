# Windows execution guidance

- Prefer native Windows PowerShell for Windows projects unless the user explicitly chooses another environment.
- Before issuing Codex execution instructions, apply the [model routing gate](model-routing.md) and state all seven required fields.
- Provide one copy-pasteable PowerShell block where practical.
- Explain the working directory and expected outputs.
- Use read-only inspection first. Do not assume that `npm test`, `npm run build`, migrations, or scripts are side-effect-free.
- Avoid `Remove-Item -Recurse -Force`, `git reset --hard`, `git clean`, `git checkout`, `git stash`, broad overwrites, or service restarts unless specifically approved.
- Do not expose credentials in command lines, transcripts, logs, or reports.
- Preserve user changes and existing project conventions.
