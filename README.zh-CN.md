**🌐 语言：** [English](./README.md) | **中文** | [Bahasa Indonesia](./README.id.md)

---

# BioPrep Validator

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.50%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Bioengineering](https://img.shields.io/badge/Bioengineering-Wet--Lab-2E7D32)](https://en.wikipedia.org/wiki/Bioengineering)
[![AI-Augmented](https://img.shields.io/badge/AI--Augmented-Safety%20Checker-7B1FA2)](https://github.com/graenvao/bioprep-validator)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit%20Cloud-FF4B4B?logo=streamlit&logoColor=white)](https://sulrr6ewwsnhffusbpqvr8.streamlit.app/)

**湿实验室计算器与化学安全实验方案检查器**

BioPrep Validator 帮助分子生物学和微生物学专业的学生正确配制试剂，并在错误到达实验台之前发现危险失误。

> 由大连理工大学（DUT）生物工程专业二年级学生开发的作品集项目。

## 在线演示

**点此试用——无需安装：** [https://sulrr6ewwsnhffusbpqvr8.streamlit.app/](https://sulrr6ewwsnhffusbpqvr8.streamlit.app/)

已部署在 Streamlit Community Cloud，部署来源为本仓库（`graenvao/bioprep-validator`，分支 `main`，主文件 `app.py`）。

---

## 背景问题

湿实验室工作在纸面上看起来很简单，但微小的配制错误会迅速累积：

- **摩尔浓度与稀释计算容易出错。** 手工换算 M、mM、µM、nM、mg/mL、µg/mL 和 %（w/v）——尤其是在时间紧张的情况下——会导致储备液浓度错误和实验失败。
- **缓冲液与培养基配方不一致。** 1× PBS、Tris-HCl、EDTA、TAE 和 LB 培养基常常凭记忆、截图或零散的实验记录配制，无法按目标体积进行换算。
- **化学不相容性容易被忽视。** 漂白剂 + 酸、叠氮化钠 + 酸或重金属、丙烯酰胺单体、溴化乙锭、苯酚/氯仿——这些危害真实存在，但在实验方案开始前很少得到系统性的检查。
- **加料顺序很重要。** 向浓酸中加水、在缓冲液配好之前加入酶，或在错误的时间加入 TEMED/APS，都可能毁掉一块凝胶，甚至引发安全事故。

BioPrep Validator 将计算、配方和安全检查集中到一个地方，让配制过程可重复、可审查。

## 工作台更新

四个工作区，提供氯化钠教学示例、输入不变时保留计算结果、JSON 导出及
参考文件 SHA-256 标识。没有匹配到安全规则不代表方案安全。

## 功能

### 1. 摩尔浓度与稀释计算器

- 使用 `C₁V₁ = C₂V₂` 进行稀释计算，支持 M、mM、µM、nM、mg/mL、µg/mL 和 %（w/v）之间的自动单位换算。
- 固体试剂质量计算器：输入摩尔浓度和体积，分子量会自动从试剂数据库中调取。
- 所选试剂的信息卡：分子式、分子量、储存温度、GHS 危害代码和实用的安全提示。

### 2. 标准缓冲液与培养基配方生成器

自动按体积换算五种实验室标准配方：

- 1× PBS
- 1 M Tris-HCl，pH 8.0
- 0.5 M EDTA，pH 8.0
- 1× TAE
- LB Broth

输入目标体积，即可获得按比例换算的配料表、配制步骤和可下载的配方。

### 3. 实验方案安全与步骤验证器

- **Protocol Safety & Step Validator：** 选择要使用的试剂并粘贴实验方案草稿。验证器会根据精选的安全规则数据库，比对试剂组合和步骤顺序。
- **审查状态：** HIGH 和 MEDIUM 需要审查；ADVISORY、NO RULE MATCHES、NOT ASSESSED 分别表示不同的状态。任何状态都不能证明安全。
- **可下载的实验方案报告：** 将验证结果导出为 `.md` 报告，用于实验记录本或提交导师审阅。

## 数据

本应用由数据驱动——计算和检查均读取本地文件，而非硬编码数值：

| File | Contents |
|---|---|
| `data/reagents_db.csv` | **35 common reagents** for molecular biology and microbiology, with formula, molecular weight, category, water solubility, storage temperature, GHS hazard codes, and safety notes. Molecular weights and formulas verified against PubChem. |
| `data/safety_rules.json` | **30 safety rules** — 18 chemical-incompatibility rules and 12 critical mixing-order rules. Each rule has `rule_id`, `trigger_reagents`, `severity` (`HIGH` / `MEDIUM` / `LOW`), `warning_message`, and `mitigation_advice`. |

涵盖的示例包括叠氮化钠 + 酸 / 重金属、漂白剂 + 酸（氯气）和漂白剂 + 氨、丙烯酰胺单体的神经毒性、溴化乙锭的致突变性、酸入水混合，以及在缓冲液配好后再加入酶。

## 系统架构

```mermaid
flowchart TD
    User([User<br/>Student / Researcher]) --> App[app.py<br/>Streamlit UI<br/>4 tabs]

    App --> Calc[src/calculator.py<br/>Dilution C1V1=C2V2<br/>Mass from molarity<br/>Buffer recipes]
    App --> Val[src/validator.py<br/>Incompatibility check<br/>Mixing-order check<br/>Markdown report]

    Calc --> CSV[(data/reagents_db.csv<br/>35 reagents<br/>PubChem-verified MW)]
    Val --> JSON[(data/safety_rules.json<br/>30 rules<br/>18 incompatibility + 12 mixing-order)]

    Calc --> Out1[Calculated mass / volume<br/>Scaled recipe table]
    Val --> Out2[Rule-matched alerts<br/>Protocol report .md]

    Tests[tests/test_calculator.py<br/>pytest] --> Calc
```

**一句话流程：** Streamlit 界面收集用户输入，`calculator.py` 执行带单位感知的计算和配方换算，`validator.py` 根据安全规则检查所选试剂和实验方案文本，结果以数字、表格和彩色警报的形式呈现。

## 项目结构

```text
bioprep-validator/
├── app.py                      # Streamlit app — 4 tabs
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── LINKEDIN_POST.md            # LinkedIn drafts for this project
├── data/
│   ├── reagents_db.csv         # 35 reagents, PubChem-verified
│   └── safety_rules.json       # 30 safety rules
├── src/
│   ├── __init__.py
│   ├── calculator.py           # Dilution, mass, unit conversion, recipes
│   └── validator.py            # Incompatibility + mixing-order validation
└── tests/
    └── test_calculator.py      # pytest unit tests for calculator.py
```

## 本地安装与运行

### 环境要求

- Python 3.10+
- `pip`

### 1. 克隆仓库

```bash
git clone https://github.com/graenvao/bioprep-validator.git
cd bioprep-validator
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 运行应用

```bash
streamlit run app.py
```

Streamlit 会输出一个本地地址（通常为 `http://localhost:8501`）。在浏览器中打开它——本应用支持移动端。

### 4. 运行测试

```bash
pytest
```

查看详细输出：

```bash
pytest tests/test_calculator.py -v
```

测试套件覆盖单位换算、稀释（`C₁V₁ = C₂V₂`）、自动查分子量的质量计算、缓冲液配方换算和输入验证。

## 使用方法

1. **Tab 1 — Molarity & Dilution Calculator：** 选择一种试剂，查看其储存条件和 GHS 信息卡，然后计算需要称量的质量或需要移取的储备液体积。
2. **Tab 2 — Buffer & Media Recipe Builder：** 选择 1× PBS、1 M Tris-HCl pH 8.0、0.5 M EDTA pH 8.0、1× TAE 或 LB Broth，输入目标体积，然后按换算后的配方操作。
3. **Tab 3 — Protocol Safety & Step Validator：** 选择计划使用的试剂，粘贴实验方案草稿步骤，点击验证，查看匹配的警报和规则覆盖范围。下载 `.md` 报告供导师审查；无匹配不等于批准。

## 技术栈

- **语言：** Python 3.10+
- **网页界面：** Streamlit
- **数据：** CSV + JSON（本地文件，纳入版本控制，运行时不调用外部 API）
- **测试：** pytest
- **来源：** PubChem 提供试剂分子式和分子量；OSHA 及标准生物化学实验室安全指南提供安全规则。

## 未来计划

- [ ] 增加更多试剂和细胞培养基配方
- [ ] 为每种试剂添加 SDS 链接
- [ ] 增加已保存实验方案的历史记录
- [ ] 增加可打印的 PDF 报告选项

## 实验室安全声明

**BioPrep Validator 是一个教育类作品集项目。它不能替代化学品安全技术说明书（SDS）、所在机构的环境健康与安全（EHS）指南或导师的指示。**

- 使用每种化学品前，请务必阅读其 SDS。
- 务必佩戴实验室要求的个人防护装备（PPE），在需要时于通风橱中操作，并遵守所在机构的废弃物处理规定。
- 本项目中的安全规则只是一个精选的起点，而非详尽的危害评估。如果某条规则与实验室的 SOP 不一致，请遵循实验室的 SOP 并咨询导师。
- 作者不对因使用本工具而造成的任何人身伤害、财产损失或实验失败承担责任。

## 作者

**Muhammad Revo Akbar Alrasyid (Revo)** — 大连理工大学（DUT）生物工程专业二年级学生，中国大连。

GitHub：[github.com/graenvao](https://github.com/graenvao)

## 许可证

MIT — 详见 [`LICENSE`](LICENSE)。
