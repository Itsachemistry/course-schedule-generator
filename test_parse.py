# -*- coding: utf-8 -*-
import re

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

def test_parse_course_info(text):
    """
    测试解析课程信息的功能
    """
    print(f"测试文本: {text}")
    
    # 更新的正则表达式来匹配新的格式
    pattern = re.compile(r'\((.*?)周\)\s*\((\d+-\d+)节\s+(\d{1,2}:\d{2}-\d{1,2}:\d{2})\)\s+(.*)')
    match = pattern.search(text)
    
    if not match:
        print(f"无法解析课程信息: {text}")
        return []

    week_part, class_period, time_part, location_teacher_part = match.groups()
    print(f"周数部分: {week_part}")
    print(f"节次部分: {class_period}")
    print(f"时间部分: {time_part}")
    print(f"地点教师部分: {location_teacher_part}")
    
    weeks = parse_weeks(week_part)
    print(f"解析的周数: {weeks}")
    
    # 分离地点和教师
    location_teacher_list = location_teacher_part.strip().split()
    teacher = location_teacher_list[-1] if location_teacher_list else "N/A"
    location = " ".join(location_teacher_list[:-1]) if len(location_teacher_list) > 1 else "N/A"
    
    # 特殊处理在线教学
    if "在线教学" in location_teacher_part:
        location = "在线教学"
        parts = location_teacher_part.strip().split()
        for i, part in enumerate(parts):
            if "在线教学" in part:
                teacher = " ".join(parts[i+1:]) if i+1 < len(parts) else "N/A"
                break
    
    print(f"地点: {location}")
    print(f"教师: {teacher}")
    print("-" * 50)

if __name__ == '__main__':
    # 测试你提供的几个例子
    test_cases = [
        "(2~3,6~7,9~11(单),12~14(双)周) (1-1节 8:00-10:40) 邯郸校区 在线教学",
        "(1~16周) (3-3节 9:55-12:30) 邯郸校区 H5301 李元",
        "(1~16周) (7-7节 13:30-15:10) 邯郸校区 HGX307 王勇",
        "(1~15周) (11-11节 18:30-21:05) 邯郸校区 H3308 王旭"
    ]
    
    for test_case in test_cases:
        test_parse_course_info(test_case)
