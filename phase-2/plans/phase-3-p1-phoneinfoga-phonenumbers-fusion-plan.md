# Phase 3-P1：PhoneInfoga + phonenumbers 融合方案实施计划

> **状态：** 计划阶段 / 待审批  
> **父级范围：** BRV Phase 2 → Phase 3 KEEP 工具接入  
> **输出目录：** `BRV/phase-2/phone-validator/`（融合工具的新目录）  
> **当前目标：** 将 phonenumbers Python 库与 PhoneInfoga Go 二进制融合为一个 Phone Validator Adapter，为 BRV 提供完整的电话号码验证能力。

---

## 0. 为什么做这个？

### 当前 PhoneInfoga 的不足

Phase 2-A5 评估发现 PhoneInfoga 的免费扫描器只生成 Google dork URL：

```text
✅ 国家匹配（从号码格式解析）
❌ 运营商检测（local 扫描器没有输出）
❌ 线路类型（需要 API key 的 numverify）
❌ 号码格式验证（需要 API key）
```

也就是说，PhoneInfoga **免费部分只验证了国家**。

### phonenumbers 能补什么？

Google 的 `phonenumbers` Python 库（libphonenumber 的 Python 移植）**完全免费、无需 API key**，可以提供：

```text
✅ 号码格式是否有效
✅ 国家是否匹配
✅ 运营商检测（carrier name）
✅ 线路类型（mobile / fixed_line / voip / toll_free）
✅ 时区
✅ 是否是有效号码
✅ E.164 标准化
```

### 融合后的效果

```text
phonenumbers（格式验证 + 国家 + 运营商 + 线路类型）
    +
PhoneInfoga（Google dork URL 生成）
    ↓
统一 PhoneValidator Adapter
    ↓
BRV VERIFICATION_SIGNAL x N
```

---

## 1. 总体架构

### 核心原则

```text
两个工具的源码都不修改
phonenumbers 作为 Python 依赖 pip install
PhoneInfoga 保留为预编译 Go 二进制
融合层是一个纯 Python Wrapper
```

### 架构图

```text
BRV Pipeline
    │
    ▼
PhoneValidator Adapter (新)
    ├── phonenumbers Python lib
    │   ├── parse(number, region)
    │   ├── is_valid_number()
    │   ├── carrier.name_for_number()
    │   ├── number_type (MOBILE/FIXED_LINE/VOIP/etc.)
    │   └── format_number(E.164)
    │
    └── PhoneInfoga Go binary (subprocess)
        ├── scan -n <number>
        └── dork URLs + googlesearch results
```

### 输出

统一 JSON：

```json
{
  "phone": "+971 2 5511187",
  "e164": "+97125511187",
  "valid": true,
  "country": "AE",
  "countryName": "United Arab Emirates",
  "carrier": "Etisalat",
  "lineType": "FIXED_LINE",
  "possibleWhatsAppCompatible": false,
  "verificationSignals": [
    {"type": "PHONE_FORMAT_VALID", "result": "POSITIVE"},
    {"type": "PHONE_COUNTRY_MATCH", "result": "POSITIVE"},
    {"type": "PHONE_CARRIER_FOUND", "result": "POSITIVE"},
    {"type": "PHONE_LINE_TYPE", "result": "FIXED_LINE"}
  ],
  "dorks": [
    "https://www.google.com/search?q=..."
  ],
  "evidence": [
    {"source": "phonenumbers", "snippet": "..."},
    {"source": "phoneinfoga", "snippet": "..."}
  ],
  "redFlags": []
}
```

---

## 2. 目录结构

```text
BRV/phase-2/phone-validator/
├── README.md
├── src/
│   ├── __init__.py
│   ├── phone_validator.py       # 融合主逻辑
│   └── phoneinfoga_runner.py    # PhoneInfoga subprocess 封装
├── tests/
│   ├── test_phonenumbers_basic.py
│   ├── test_phoneinfoga_runner.py
│   └── test_phone_validator_fusion.py
├── samples/
│   └── test_phones.json          # 测试样本
└── phoneinfoga/
    └── phoneinfoga               # Go binary 软链接
```

---

## 3. 中型任务拆解

---

# Task P1-A：环境准备 — 安装 phonenumbers + 确认 PhoneInfoga binary

## 目标

在 `BRV/phase-2/phone-validator/` 隔离环境中安装 phonenumbers，确认 PhoneInfoga binary 可访问。

## 小任务

### P1-A1：创建 phone-validator 目录结构

### P1-A2：创建隔离 venv

```bash
python3 -m venv .venv
```

### P1-A3：安装 phonenumbers

```bash
.venv/bin/pip install phonenumbers
```

### P1-A4：链接 PhoneInfoga binary

```bash
# 从已有的 phase-2/external-tools/phoneinfoga/phoneinfoga 软链接过来
```

### P1-A5：验证两种工具都可用

```bash
.venv/bin/python -c "import phonenumbers; print(phonenumbers.__version__)"
./phoneinfoga/phoneinfoga version
```

## 验收

```text
phonenumbers import 成功
./phoneinfoga/phoneinfoga version 输出 "PhoneInfoga 2.11.0"
```

---

# Task P1-B：phonenumbers 基础功能封装（TDD）

## 目标

封装 `phonenumbers` 最常用的 6 个功能为纯函数，带测试。

## 小任务

### P1-B1：parse_and_validate() RED 测试

测试内容：

```python
def test_valid_uae_mobile():
    result = parse_and_validate("+971501234567")
    assert result["valid"] is True
    assert result["countryCode"] == 971

def test_invalid_number():
    result = parse_and_validate("+971123")
    assert result["valid"] is False
```

### P1-B2：实现 parse_and_validate() GREEN

### P1-B3：detect_carrier() RED 测试

```python
def test_etisalat_carrier():
    # +971 50 is Etisalat mobile
    carrier = detect_carrier("+971501234567", "AE")
    assert carrier == "Etisalat"
```

### P1-B4：实现 detect_carrier() GREEN

### P1-B5：detect_line_type() RED 测试

```python
def test_mobile_vs_landline():
    assert detect_line_type("+971501234567", "AE") == "MOBILE"
    assert detect_line_type("+97125511187", "AE") == "FIXED_LINE"
```

### P1-B6：实现 detect_line_type() GREEN

### P1-B7：is_whatsapp_compatible() RED 测试

规则：Mobile + 支持 WhatsApp 的国家 → 可能兼容。

### P1-B8：实现 is_whatsapp_compatible() GREEN

### P1-B9：format_e164() RED 测试

```python
def test_e164_formatting():
    assert format_e164("+971 50 123 4567") == "+971501234567"
```

### P1-B10：实现 format_e164() GREEN

## 验收

```text
6 个函数全部测试通过
```

---

# Task P1-C：PhoneInfoga Runner 封装（TDD）

## 目标

把 PhoneInfoga subprocess 调用封装成一个轻量 runner，返回解析后的结果。

## 小任务

### P1-C1：run_phoneinfoga_scan() RED 测试

```python
def test_scan_emsteel_landline():
    result = run_phoneinfoga_scan("+97125511187", phoneinfoga_bin=BIN)
    assert result["exitCode"] == 0
    assert len(result["dorks"]) >= 20
    assert result["countryCode"] == 971
```

### P1-C2：实现 run_phoneinfoga_scan() GREEN

封装：

```python
def run_phoneinfoga_scan(phone: str, phoneinfoga_bin: Path, timeout: int = 120) -> dict:
    # subprocess.run([phoneinfoga_bin, 'scan', '-n', phone])
    # parse stdout: extract dork URLs, country
```

### P1-C3：capture_dork_urls() RED 测试

从 PhoneInfoga stdout 提取 dork URL 列表。

### P1-C4：实现 capture_dork_urls() GREEN

## 验收

```text
PhoneInfoga runner 封装完整
能解析 dork URL 列表
能处理 phoneinfoga 超时/错误
```

---

# Task P1-D：PhoneValidator 融合器（TDD）

## 目标

把 phonenumbers 封装 + PhoneInfoga runner 融合为一个 `validate_phone()` 函数。

## 小任务

### P1-D1：validate_phone() 融合 RED 测试

```python
def test_validate_emsteel_landline():
    result = validate_phone("+97125511187")
    assert result["valid"] is True
    assert result["country"] == "AE"
    assert result["lineType"] == "FIXED_LINE"
    assert result["carrier"] is not None
    assert len(result["verificationSignals"]) >= 4
    assert len(result["dorks"]) >= 20
```

### P1-D2：实现融合函数 GREEN

```python
def validate_phone(phone: str, region: str = None, run_phoneinfoga: bool = True) -> dict:
    # 1. phonenumbers: parse, validate, carrier, line type, e164
    # 2. PhoneInfoga: dork URLs (optional, if binary available)
    # 3. assemble unified result dict
```

### P1-D3：降级策略测试

当 PhoneInfoga binary 不存在时，返回 phonenumbers-only 结果。

### P1-D4：红牌规则测试

```python
def test_red_flags():
    # +86 → 红牌
    # +91 → 红牌
    # invalid format → 红牌
```

### P1-D5：实现红牌逻辑 GREEN

## 验收

```text
validate_phone() 返回完整融合结果
降级策略有效
红牌检测正确
```

---

# Task P1-E：BRV Adapter 映射层

## 目标

把 `validate_phone()` 输出映射成 BRV 标准对象。

## 小任务

### P1-E1：适配为 BRV AdapterOutput 格式 RED 测试

```python
def test_adapter_output_shape():
    output = phone_to_adapter_output(validate_result)
    assert output["toolName"] == "phone_validator"
    assert "verificationSignals" in output["signals"]
    assert "evidence" in output
```

### P1-E2：实现 BRV 映射 GREEN

```python
def phone_to_adapter_output(validated: dict) -> dict:
    return {
        "toolName": "phone_validator",
        "signals": {"verificationSignals": [...]},
        "evidence": [...],
        "errors": []
    }
```

## 验收

```text
输出符合 BRV AdapterOutput schema
phonenumbers 信号映射正确
PhoneInfoga dork URL 映射为 evidence
红牌映射为信号
```

---

# Task P1-F：文档 + 测试样本

## 目标

写 README、测试样本、使用说明。

## 小任务

### P1-F1：写 README.md

### P1-F2：准备 sample_phones.json（含 UAE/UAE fake US/India/China 各 1 个）

### P1-F3：运行全量测试 + 回归 + checkpoint

---

## 4. 实施顺序

```text
P1-A 环境准备
P1-B phonenumbers 封装（6 个函数）
P1-C PhoneInfoga runner 封装
P1-D 融合器
P1-E BRV adapter 映射
P1-F 文档 + 全量测试
```

---

## 5. 验收标准

Phase 3-P1 完成后应该能满足：

```text
1. pip install phonenumbers 可直接使用（零 API key）
2. PhoneInfoga binary 保留原有源码不变
3. validate_phone("+971501234567") 返回：
   - valid / country / carrier / lineType / isWhatsAppCompatible
   - dork URLs（如果 PhoneInfoga binary 可用）
4. 输出可映射为 BRV AdapterOutput
5. 红牌检测（+86/+91/无效号码）
6. 降级策略（无 PhoneInfoga binary 时继续工作）
```

---

## 6. 不变量

```text
1. 不修改 phonenumbers 库源码（pip install 官方包）
2. 不修改 PhoneInfoga Go 源码（保留预编译 binary）
3. 融合层为纯 Python，零新依赖
4. 不写 leads.db
5. 不修改 URL Manager
```

---

## 7. 下一步

等待本计划审批后，进入：

```text
P1-A 环境准备
```
