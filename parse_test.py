import re

def parse_txt_test(file_path):
    """
    ✅ ИСПРАВЛЕННЫЙ парсер - поддержка A/А, B/Б, V/В, G/Г
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()
    
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    result = []
    i = 0
    
    while i < len(lines):
        line = lines[i]
        
        if re.match(r'^\d+\.\s+', line):
            question = line
            
            answers = {}
            correct = None
            
            i += 1
            while i < len(lines) and not re.match(r'^\d+\.\s+', lines[i]):
                current_line = lines[i]
                
                # Правильный ответ
                if 'Правильный ответ:' in current_line:
                    match = re.search(r'Правильный ответ[с]?:\s*([АБВГ])', current_line)
                    if match:
                        correct = match.group(1).strip()
                
                # ✅ ИЩЕМ И латинские И кириллические буквы!
                # Латинские: A., B., V., G.
                # Кириллические: А., Б., В., Г.
                match_lat = re.match(r'^([AVGB])\.\s*(.+)', current_line)
                match_cyr = re.match(r'^([АБВГ])\.\s*(.+)', current_line)
                
                if match_lat:
                    letter, answer = match_lat.groups()
                    # Преобразуем латинские в кириллицу для единообразия
                    letter_map = {'A': 'А', 'B': 'Б', 'V': 'В', 'G': 'Г'}
                    letter = letter_map.get(letter, letter)
                    answers[letter] = answer.strip()
                elif match_cyr:
                    letter, answer = match_cyr.groups()
                    answers[letter] = answer.strip()
                
                i += 1
            
            # Формируем кортеж
            if correct and len(answers) >= 1:
                answer_list = [''] * 4
                for letter, text in answers.items():
                    idx = ord(letter) - ord('А')
                    if 0 <= idx < 4:
                        answer_list[idx] = text
                
                full_tuple = tuple([question] + answer_list + [correct])
                result.append(full_tuple)
            
            continue
        
        i += 1
    
    return result
