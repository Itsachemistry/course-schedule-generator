# 课程表生成器

这是一个将Excel格式的课程表转换为ICS日历文件的Python工具。

## 功能特点

- 📅 从Excel文件读取课程安排
- 🕐 支持复杂的周数模式（如单双周、特定周数范围）
- 🌏 正确处理中国时区（Asia/Shanghai）
- 📍 智能合并同一时间的多个教室位置
- 🔄 自动去重，避免重复事件
- 📱 生成标准ICS格式，兼容各种日历应用

## 文件说明

- `generate_ics_excel.py` - 主程序文件
- `schedule.xlsx` - 课程表数据文件（Excel格式）
- `courses.ics` - 生成的日历文件

## 使用方法

1. 确保已安装所需的Python库：
   ```bash
   pip install pandas openpyxl pytz ics
   ```

2. 将课程表数据放入 `schedule.xlsx` 文件

3. 运行脚本：
   ```bash
   python generate_ics_excel.py
   ```

4. 将生成的 `courses.ics` 文件导入到您的日历应用中

## 依赖库

- pandas 2.2.2
- openpyxl 3.1.5
- pytz 2024.1
- ics

## 学期配置

默认学期开始时间：2025年9月7日（第一周的星期日）

如需修改，请编辑 `generate_ics_excel.py` 中的 `SEMESTER_START_DATE` 变量。
