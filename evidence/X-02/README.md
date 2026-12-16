# X-02 证据包说明（OTA 更新安装全链，rubric F）

- 快照：SNAP-2026-12-15（rootfs_x 只读解包树，只读 SSH 取对象）。运行窗口：设备只读探针（见 10 的 date/uptime）。
- 输入（5 个对象，哈希见 01；与 L1-03/L7-04 记录的前缀一致）：
  ota_mgr（47,336 B）、ota_download（109,144 B）、update_engine（102,024 B）、libydhal_ota.so（10,000 B）、libdmgr.so.1（2,880,784 B）。
- 方法：
  1. 纯静态：AArch64 反汇编（capstone 5.0.7）解析 eh_frame 函数边界、ADRP/ADD/LDR 取地址 xref、BL→PLT 调用名；stdlib Python 解析 ELF（sections/dynsym/needed/eh_frame_hdr）。
  2. 派生静态证据 01..09：动作表/跳转表、响应 JSON 字段表、状态机调用序列、shm 访问器偏移、update_engine 签名相关导入与字面量、ota_download 流程字面量、ADUPS 端点/字段、SKU 表计数（不打印值）。
  3. 只读运行窗口：ssh stdin 执行 probe_live_x02.sh（ps /proc fd maps environ / ls / od / cat / update_engine --misc=display）；未写设备、未联网触发更新。
  4. 实测日志：读取既有的 /userdata/applog/ota.log（启动期历史日志，含 ADUPS 注册与 3 次 checkVersion 明文 HTTP 请求），脱敏后为 11。
- 脱敏：IPv4→<IP>（私网 /16 段→<pen-ip>）；32+ hex→<REDACTED-CRED len=N>；/product/<id>/<token>→<TOKEN-REDACTED>；长数字→<SN-REDACTED>；
  SKU 表 60 条 productSecret 值与 productId 列表不进入公开证据（仅 09 计数）；二进制/原始日志不入 evidence/。
- Tier 0（私有 vault，路径仅作相对引用）：vault_evidence_raw/X-02/ota.log.raw（原始日志，含 productSecret）、raw_probe_runtime.txt、UpdateInfo.raw。
- 文件：
  - 01_inputs_binaries.txt：5 对象字节数、sha256、DT_NEEDED、段、dynsym 统计、导出符号。
  - 02_ota_mgr_control_protocol.txt：yd_ota_mgr.control 的 15 动作表（id↔名字↔处理分支）、响应 schema/状态分派、事件 id 61/62、实测消息。
  - 03_ota_mgr_functions.txt：ota_mgr 函数表（调用 + 字面量；SKU 表段跳过）。
  - 04_ota_mgr_state_machine.txt：版本读取、检查线程、回调通知 1–3/4–8、下载 worker、安装 launcher、unpack。
  - 05_ota_mgr_shm_and_files.txt：ota_shm_data 访问器偏移与布局、mmap/锁/日志文件。
  - 06_update_engine_verify.txt：导入（仅 MD5_* 为密码学）、"md5 : not support sign image." 字面量及所属函数、/tmp/UpdateInfo 写入者、misc/partition CLI。
  - 07_ota_download_flow.txt：导入（无密码学）、update_engine/hpatchz/rkupdate/md5sum 调用串、/tmp/UpdateInfo 删除与 ota_finish 收尾。
  - 08_adups_protocol.txt：ADUPS v1/v2 端点 18 条 + 统计 2 条、iotapi.abupdate.com、URL 模板、协议字段、verify_file* 名称、明文 HTTP 实测。
  - 09_sku_table_counts.txt：嵌入 SKU 表计数（60 条记录 / 60 个 32-hex / 59 个 10 位 id / 32 个 SKU 码）。
  - 10_live_probe_runtime.txt / 11_live_ota_log_sanitized.txt：运行实测（脱敏）。
- 复现：
  A) 静态（有 capstone 的 Python 环境）：
     export OTA_BIN_DIR=<临时目录>   # 放入 rootfs_x 的 5 个对象，文件名见上
     python3 evidence/X-02/scripts/x02_analysis.py --bin-dir "$OTA_BIN_DIR" --out-dir evidence/X-02
  B) 运行窗口（只读；设备地址/密钥由调用方传入，不写入脚本）：
     ssh -i <key> -p <port> root@<pen-ip> 'sh -s' < evidence/X-02/scripts/probe_live_x02.sh > <vault>/raw_probe_runtime.txt
     # 另将 /userdata/applog/ota.log 以 base64 或 scp 方式存入 <vault>/ota.log.raw（Tier 0）
     python3 evidence/X-02/scripts/sanitize_live_x02.py --raw-probe <vault>/raw_probe_runtime.txt --raw-log <vault>/ota.log.raw --out-dir evidence/X-02
  C) python3 evidence/X-02/scripts/make_manifest.py
- 限制：无可用 OTA 更新包，未触发下载/安装/重启/切槽/回退；checkVersion 仅实测到“无新版本”。未做故障注入。
  libdmgr 的 sign/create_signature_data 算法未反汇编；下载阶段 URL/证书策略未实测；update_engine 的 MD5-only 结论仅基于导入与字面量。
