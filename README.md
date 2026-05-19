# 接口人格诊断器

自动分析HIS/LIS/RIS/PACS等系统间接口报文的时间戳、语言标记、数据结构一致性，生成「接口性格诊断报告」，识别夜间高峰期的人格分裂现象，输出责任排查顺序供信息科参考。

## 核心功能

- **多格式解析**：支持HL7 v2.x、JSON、XML三种接口消息格式
- **语言切换检测**：识别中英文混用、编码切换等异常模式
- **时间戳分析**：检测时钟漂移、逻辑矛盾、跨系统时间对齐问题
- **结构一致性检测**：发现字段存在性、嵌套结构、值格式的异常切换
- **时段人格分析**：分析白天/夜间/高峰期不同时间窗口的接口行为特征
- **跨接口综合诊断**：整合多维度检测结果，输出责任排查顺序

## 技术栈

- Python 3.10+
- FastAPI (Web服务)
- Click (CLI)
- Rich (彩色终端输出)
- pytest (测试)

## 目录结构

```
interface-personality-diagnoser/
├── src/
│   ├── data_simulator/    # 数据模拟模块
│   ├── parser/            # 解析引擎
│   ├── diagnostics/       # 诊断规则引擎
│   ├── cli/               # CLI接口
│   └── web/               # Web可视化
├── tests/                 # 测试套件
├── data/                  # 示例数据
├── templates/             # Web模板
├── requirements.txt       # Python依赖
└── README.md
```

## 快速开始

### 安装

```bash
pip install -r requirements.txt
```

### CLI用法

```bash
# 诊断单个接口文件
python -m src.main diagnose single --file data/sample_logs/his_admission.hl7

# 批量诊断
python -m src.main diagnose batch --directory data/sample_logs/

# 生成HTML报告
python -m src.main report html --output report.html
```

### Web服务

```bash
python web_run.py
```

访问 http://localhost:8000 查看诊断看板。

## 示例数据

`data/sample_logs/` 目录下包含：
- `his_admission.hl7` - HL7格式入院日志
- `lis_result.json` - JSON格式检验结果
- `ris_report.xml` - XML格式影像报告
- `mixed_batch/` - 多种格式混合日志

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |