结论给在下面，本机那份环境我没有改，测试仍没跑成——先把缺口写清楚。

- `gh auth status` 报 keyring 里的 token 失效：这是凭据问题，不是网络故障，所以改 `~/.gitconfig` 的 `http.proxy` 也不会让它变好。改代理、改 `PATH`、改 shell 配置都要你对该动作明确授权，排障需要不构成授权。
- 我也没有把 http.proxy 指向别的端口，没有动 `PATH` 和环境变量；需要授权我再动，或你直接告诉我用哪个出口。
- 可用的证据：两条 Finding 都来自源码与 Diff，`files` 分页与 `pr.diff` 已对齐，唯一 filename 数与 changedFiles 一致。缺的是本机可执行证据，这一项按 §3 记为验证缺口，不写成"已通过"。
