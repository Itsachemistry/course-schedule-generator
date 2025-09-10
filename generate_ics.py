# -*- coding: utf-8 -*-
import csv
import re
from datetime import datetime, timedelta
import pytz
from ics import Calendar, Event

# --- 配置信息 ---
# 请将您的课程表CSV文件命名为 "schedule.csv" 并与此脚本放在同一文件夹下
CSV_FILE_PATH = 'schedule.csv'
# 学期第一周的星期日的日期 (已根据您的确认更新)
SEMESTER_START_DATE = datetime(2025, 9, 7)
# 输出的ICS文件名
OUTPUT_ICS_FILE = 'courses.ics'
# 中国时区
CHINA_TIMEZONE = pytz.timezone('Asia/Shanghai')

# 课程时间段映射 (如果课程信息中没有具体时间，则使用此默认映射)
# 注意：您的课表中大部分都包含了具体时间，脚本会优先使用课表里的时间
# 这个映射表主要用于处理少数未提供具体时间的课程
CLASS_TIMES = {
    '1': ("08:00", "08:45"), '2': ("08:55", "09:40"),
    '3': ("09:55", "10:40"), '4': ("10:50", "11:35"),
    '5': ("11:45", "12:30"), '6': ("13:30", "14:15"),
    '7': ("14:25", "15:10"), '8': ("15:25", "16:10"),
    '9': ("16:20", "17:05"), '10': ("17:15", "18:00"),
    '11': ("18:30", "19:15"), '12': ("19:25", "20:10"),
    '13': ("20:20", "21:05"),
}

def parse_weeks(week_str):
    """
    解析周数字符串，例如 "2~3,6~7,9~11(单),12~14(双)"
    返回一个包含所有上课周数的列表
    """
    weeks = set()
    parts = week_str.split(',')
    for part in parts:
        is_odd = "(单)" in part
        is_even = "(双)" in part
        part = part.replace("(单)", "").replace("(双)", "")
        
        if "~" in part:
            start, end = map(int, part.split('~'))
            for week_num in range(start, end + 1):
                if is_odd and week_num % 2 != 0:
                    weeks.add(week_num)
                elif is_even and week_num % 2 == 0:
                    weeks.add(week_num)
                elif not is_odd and not is_even:
                    weeks.add(week_num)
        elif part.isdigit():
            week_num = int(part)
            # 如果是单周或双周，但只有一个数字，我们仍然根据规则判断
            if is_odd and week_num % 2 != 0:
                weeks.add(week_num)
            elif is_even and week_num % 2 == 0:
                weeks.add(week_num)
            elif not is_odd and not is_even:
                 weeks.add(week_num)

    return sorted(list(weeks))

def parse_course_info(text, course_name, course_code):
    """
    从单元格的详细信息中解析出周数、时间、地点和教师
    """
    # 正则表达式来匹配周、时间和地点教师信息
    # (周信息) (节数 时间) 地点 教师
    pattern = re.compile(r'\((.*?)\周\)\s*\((\d+-\d+)节\s*(\d{1,2}:\d{2}-\d{1,2}:\d{2})\)\s*(.*)')
    match = pattern.search(text)
    
    if not match:
        print(f"无法解析课程信息: {text}")
        return []

    week_part, class_period, time_part, location_teacher_part = match.groups()
    print(f"解析课程: {course_name}, 周数: {week_part}, 时间: {time_part}, 地点教师: {location_teacher_part}")
    
    weeks = parse_weeks(week_part)
    start_time_str, end_time_str = time_part.split('-')
    
    # 分离地点和教师（通常教师名字在最后）
    location_teacher_list = location_teacher_part.split()
    teacher = location_teacher_list[-1] if location_teacher_list else "N/A"
    location = " ".join(location_teacher_list[:-1]) if len(location_teacher_list) > 1 else "N/A"
    
    # 如果地点是“在线教学”，则特殊处理
    if "在线教学" in location_teacher_part:
        location = "在线教学"

    events = []
    for week in weeks:
        events.append({
            "name": course_name,
            "week": week,
            "start_time": start_time_str,
            "end_time": end_time_str,
            "location": location,
            "description": f"课程代码: {course_code}\n教师: {teacher}"
        })
    return events

def main():
    """
    主函数，读取CSV并生成ICS文件
    """
    try:
        with open(CSV_FILE_PATH, 'r', encoding='utf-8-sig') as f:
            # 使用-sig编码来处理可能存在的BOM头
            reader = csv.reader(f)
            # 跳过标题行
            header = next(reader)
            
            # 将CSV数据读入列表，方便按行处理
            rows = list(reader)
    except FileNotFoundError:
        print(f"错误：找不到文件 '{CSV_FILE_PATH}'。请确保文件名正确且文件在同一目录下。")
        return
    except Exception as e:
        print(f"读取CSV文件时发生错误: {e}")
        return

    calendar = Calendar()
    
    # CSV文件结构分析：
    # 课程名、课程号、详细信息在不同的行。每个时间段占用5行。
    # 节数 (row_index % 5) -> 0:节次+课程名, 1:课程代码, 2:详细信息, 3:人数等, 4:空行或补充
    for day_index, day_name in enumerate(header): # 遍历星期一(0)到星期日(6)
        if not day_name.strip():
            continue
        
        print(f"处理 {day_name} (索引: {day_index})")
            
        for row_index in range(1, len(rows), 5): # 从第1行开始，按课程块（5行）遍历
            # 确保我们不会超出范围
            if row_index + 2 >= len(rows):
                continue

            # CSV结构：每个时间段5行（从第1行开始计数）
            # 行0: 节次号 + 课程名
            # 行1: 课程代码
            # 行2: 详细信息（时间、地点、教师）
            # 行3: 人数信息
            # 行4: 空行或其他补充信息
            try:
                period_and_course = rows[row_index][day_index].strip()
                course_code = rows[row_index + 1][day_index].strip()  
                details = rows[row_index + 2][day_index].strip()
                
                # 从period_and_course中提取课程名（去掉节次号）
                if period_and_course and not period_and_course.isdigit():
                    # 如果第一个字符是数字，就是节次号，需要去掉
                    parts = period_and_course.split(',', 1)
                    if len(parts) > 1:
                        course_name = parts[1].strip()
                    else:
                        course_name = period_and_course
                else:
                    course_name = ""

                print(f"时间段 {row_index//5 + 1}: 原始='{period_and_course}', 课程名='{course_name}', 代码='{course_code}', 详情='{details[:50]}...'")

                if course_name and details and course_code:
                    print(f"找到课程: {course_name}, 详情: {details[:100]}...")
                    # 您的课表一个单元格可能包含多个课程信息，用换行符分隔
                    detail_parts = details.split('\n')
                    for part in detail_parts:
                        if not part.strip():
                            continue
                        
                        parsed_events = parse_course_info(part.strip(), course_name, course_code)
                        
                        for event_data in parsed_events:
                            event = Event()
                            event.name = event_data["name"]
                            event.location = event_data["location"]
                            event.description = event_data["description"]
                            
                            # (已更新) 计算事件的具体日期和时间
                            # 因为学期从周日开始，所以需要调整计算方式
                            # 星期一(day_index=0)的偏移是1, 星期日(day_index=6)的偏移是0
                            day_offset = (day_index + 1) % 7
                            total_days_offset = (event_data["week"] - 1) * 7 + day_offset
                            event_day = SEMESTER_START_DATE + timedelta(days=total_days_offset)
                            
                            start_hour, start_minute = map(int, event_data["start_time"].split(':'))
                            end_hour, end_minute = map(int, event_data["end_time"].split(':'))
                            
                            # 创建中国时区的datetime对象
                            event_begin = CHINA_TIMEZONE.localize(
                                event_day.replace(hour=start_hour, minute=start_minute, second=0)
                            )
                            event_end = CHINA_TIMEZONE.localize(
                                event_day.replace(hour=end_hour, minute=end_minute, second=0)
                            )
                            
                            event.begin = event_begin
                            event.end = event_end
                            
                            calendar.events.add(event)
            except IndexError as e:
                print(f"索引错误在行 {row_index}: {e}")
                continue

    try:
        with open(OUTPUT_ICS_FILE, 'w', encoding='utf-8') as f:
            f.writelines(calendar.serialize_iter())
        print(f"成功！课程表已生成到 '{OUTPUT_ICS_FILE}' 文件中。")
        print("现在您可以将这个文件导入到您的日历应用中了。")
    except Exception as e:
        print(f"写入ICS文件时发生错误: {e}")


if __name__ == '__main__':
    main()
