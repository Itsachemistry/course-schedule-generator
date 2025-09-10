# -*- coding: utf-8 -*-
import pandas as pd
import re
from datetime import datetime, timedelta
import pytz
from ics import Calendar, Event

# --- 配置信息 ---
EXCEL_FILE_PATH = 'schedule.xlsx'
# 学期第一周的星期日的日期
SEMESTER_START_DATE = datetime(2025, 9, 7)
# 输出的ICS文件名
OUTPUT_ICS_FILE = 'courses.ics'
# 中国时区
CHINA_TIMEZONE = pytz.timezone('Asia/Shanghai')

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
    if not text or pd.isna(text):
        return []
    
    text = str(text).strip()
    
    # 更新的正则表达式来匹配新的格式
    # 匹配 (周数) (节数 时间) 地点 教师 的格式
    pattern = re.compile(r'\((.*?)周\)\s*\((\d+-\d+)节\s+(\d{1,2}:\d{2}-\d{1,2}:\d{2})\)\s+(.*)')
    match = pattern.search(text)
    
    if not match:
        print(f"无法解析课程信息: {text}")
        return []

    week_part, class_period, time_part, location_teacher_part = match.groups()
    print(f"解析课程: {course_name}, 周数: {week_part}, 时间: {time_part}, 地点教师: {location_teacher_part}")
    
    weeks = parse_weeks(week_part)
    start_time_str, end_time_str = time_part.split('-')
    
    # 分离地点和教师
    location_teacher_parts = location_teacher_part.strip().split()
    
    # 特殊处理在线教学
    if "在线教学" in location_teacher_part:
        # 查找在线教学的位置
        for i, part in enumerate(location_teacher_parts):
            if "在线教学" in part:
                # 地点包括在线教学之前的所有部分加上在线教学
                location_parts = location_teacher_parts[:i] + ["在线教学"]
                location = " ".join(location_parts)
                # 教师是在线教学之后的部分
                teacher_parts = location_teacher_parts[i+1:]
                teacher = " ".join(teacher_parts) if teacher_parts else "N/A"
                break
        else:
            # 如果没找到单独的"在线教学"，可能是和其他词连在一起
            location = "在线教学"
            teacher = "N/A"
    else:
        # 常规情况：最后一个词是教师，其他是地点
        if location_teacher_parts:
            teacher = location_teacher_parts[-1]
            location = " ".join(location_teacher_parts[:-1]) if len(location_teacher_parts) > 1 else "N/A"
        else:
            teacher = "N/A"
            location = "N/A"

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
    主函数，读取Excel并生成ICS文件
    """
    try:
        # 读取Excel文件
        df = pd.read_excel(EXCEL_FILE_PATH, header=0)
        print("Excel文件读取成功！")
        print(f"数据维度: {df.shape}")
        
    except FileNotFoundError:
        print(f"错误：找不到文件 '{EXCEL_FILE_PATH}'。请确保文件名正确且文件在同一目录下。")
        return
    except Exception as e:
        print(f"读取Excel文件时发生错误: {e}")
        return

    calendar = Calendar()
    processed_courses = set()  # 用于去重
    unique_events = set()  # 用于去重具体的课程事件
    course_schedules = {}  # 用于聚合同一课程的所有安排
    
    # 获取星期列名
    day_columns = [col for col in df.columns if '星期' in str(col)]
    print(f"找到的星期列: {day_columns}")
    
    # 处理每一天的课程
    for day_col in day_columns:
        day_name = day_col
        day_index = day_columns.index(day_col)
        print(f"\n处理 {day_name} (索引: {day_index})")
        
        # 遍历每一行，寻找课程信息
        for row_idx in range(len(df)):
            try:
                cell_value = df.iloc[row_idx][day_col]
                
                if pd.isna(cell_value) or str(cell_value).strip() == '':
                    continue
                
                cell_str = str(cell_value).strip()
                
                # 检查这是否是详细信息行（包含时间和地点）
                if re.search(r'\d+.*周.*\d+-\d+节\s+\d{1,2}:\d{2}-\d{1,2}:\d{2}', cell_str):
                    details = cell_str
                    course_name = None
                    course_code = None
                    
                    # 向前查找课程名和代码
                    for back_offset in range(1, min(6, row_idx + 1)):  # 扩大搜索范围
                        back_row = row_idx - back_offset
                        back_value = df.iloc[back_row][day_col]
                        if not pd.isna(back_value) and str(back_value).strip():
                            back_str = str(back_value).strip()
                            if re.match(r'^[A-Z]{2,}\d+\.\d+$', back_str):  # 课程代码格式
                                course_code = back_str
                            elif (not re.search(r'人数:|周.*节.*\d{1,2}:\d{2}-\d{1,2}:\d{2}|^\(.*周\)', back_str) 
                                  and not back_str.isdigit() 
                                  and len(back_str) < 50 
                                  and not course_name):  # 只取第一个符合条件的课程名
                                course_name = back_str
                    
                    # 确保我们找到了课程名和代码
                    if course_name and course_code and details:
                        # 创建课程的唯一标识符（课程名+代码+星期）
                        course_key = f"{course_name}_{course_code}_{day_index}"
                        
                        # 如果这是第一次遇到这门课程，初始化
                        if course_key not in course_schedules:
                            course_schedules[course_key] = {
                                'name': course_name,
                                'code': course_code,
                                'day_index': day_index,
                                'schedules': []
                            }
                        
                        # 添加这个具体的安排信息
                        course_schedules[course_key]['schedules'].append(details)
                        
                        print(f"收集课程信息: {course_name}, 代码: {course_code}")
                        print(f"详细信息: {details}")
                        
            except Exception as e:
                print(f"处理行 {row_idx} 时发生错误: {e}")
                continue

    # 处理聚合的课程信息
    print("\n开始处理聚合的课程信息...")
    for course_key, course_info in course_schedules.items():
        print(f"\n处理课程: {course_info['name']} ({course_info['code']})")
        print(f"共找到 {len(course_info['schedules'])} 个安排信息")
        
        # 解析所有安排信息
        all_events = []
        for schedule_detail in course_info['schedules']:
            parsed_events = parse_course_info(schedule_detail, course_info['name'], course_info['code'])
            all_events.extend(parsed_events)
        
        # 按日期和时间分组事件，合并相同时间的不同地点
        grouped_events = {}
        for event_data in all_events:
            # 使用日期+时间作为分组键
            group_key = f"{event_data['week']}_{event_data['start_time']}_{event_data['end_time']}"
            
            if group_key not in grouped_events:
                grouped_events[group_key] = event_data.copy()
            else:
                # 如果时间相同但地点不同，合并地点信息
                existing_location = grouped_events[group_key]['location']
                new_location = event_data['location']
                if new_location not in existing_location:
                    grouped_events[group_key]['location'] = f"{existing_location}、{new_location}"
        
        # 为每个合并后的事件生成日历条目
        for event_data in grouped_events.values():
            # 计算事件的具体日期和时间
            day_offset = (course_info['day_index'] + 1) % 7
            total_days_offset = (event_data["week"] - 1) * 7 + day_offset
            event_day = SEMESTER_START_DATE + timedelta(days=total_days_offset)
            
            start_hour, start_minute = map(int, event_data["start_time"].split(':'))
            end_hour, end_minute = map(int, event_data["end_time"].split(':'))
            
            # 创建事件的唯一标识符
            event_unique_id = f"{event_data['name']}_{event_day.strftime('%Y%m%d')}_{event_data['start_time']}_{event_data['end_time']}_{event_data['location']}_{event_data.get('description', '')}"
            
            # 检查是否已经添加过相同的事件
            if event_unique_id in unique_events:
                print(f"跳过重复事件: {event_data['name']} 在 {event_day.strftime('%Y-%m-%d')} {event_data['start_time']}-{event_data['end_time']} 地点: {event_data['location']}")
                continue
            
            unique_events.add(event_unique_id)
            print(f"添加事件: {event_data['name']} 在 {event_day.strftime('%Y-%m-%d')} {event_data['start_time']}-{event_data['end_time']} 地点: {event_data['location']}")
            
            event = Event()
            event.name = event_data["name"]
            event.location = event_data["location"]
            event.description = event_data["description"]
            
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

    try:
        with open(OUTPUT_ICS_FILE, 'w', encoding='utf-8') as f:
            f.writelines(calendar.serialize_iter())
        print(f"\n成功！课程表已生成到 '{OUTPUT_ICS_FILE}' 文件中。")
        print(f"共添加了 {len(calendar.events)} 个课程事件。")
        print("现在您可以将这个文件导入到您的日历应用中了。")
    except Exception as e:
        print(f"写入ICS文件时发生错误: {e}")


if __name__ == '__main__':
    main()
