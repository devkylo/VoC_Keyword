import sys
import os
import time
import urllib.parse
from datetime import datetime, timedelta
import requests
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLineEdit, QTextEdit, QLabel, QDialog
from PyQt5.QtCore import QTimer

class KeywordApp(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.keywords = [""] * 5  # 5개의 키워드 초기화
        self.groupkeywords = [""] * 10  # 5개의 그룹 키워드 초기화
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.keyword_paths = [os.path.join(self.base_dir, "저장", f"keyword_save{i + 1}.txt") for i in range(5)]
        self.groupkeyword_paths = [os.path.join(self.base_dir, "저장", f"groupkeyword_save{i + 1}.txt") for i in range(10)]
        os.makedirs(os.path.dirname(self.keyword_paths[0]), exist_ok=True)  # 필요한 경우 경로에 디렉토리 생성
        os.makedirs(os.path.dirname(self.groupkeyword_paths[0]), exist_ok=True)  # 필요한 경우 경로에 디렉토리 생성
        self.load_keywords()
        self.load_groupkeywords()

        # 실행 타이머 설정
        self.execution_timer = QTimer(self)
        self.execution_timer.timeout.connect(lambda: self.update_data(self.keywords, self.groupkeywords))

    def initUI(self):
        self.setWindowTitle('검색어 감시')
        layout = QVBoxLayout()

        # 현재 시간 표시 라벨 추가
        self.time_label = QLabel(self)
        self.update_time()  # 초기 시간 설정

        # 타이머 설정 (1초마다 업데이트)
        timer = QTimer(self)
        timer.timeout.connect(self.update_time)
        timer.start(1000)  # 1초마다 실행

        # 출력 텍스트 영역
        self.output_text = QTextEdit(self)
        self.output_text.setReadOnly(True)

        # 설정 버튼
        set_button = QPushButton('설 정', self)
        set_button.clicked.connect(self.open_settings_window)

        # 그룹 설정 버튼
        group_set_button = QPushButton('그룹 설정', self)
        group_set_button.clicked.connect(self.open_group_settings_window)

        # 업데이트 버튼
        self.update_button = QPushButton('실 행', self)
        self.update_button.setCheckable(True)
        self.update_button.clicked.connect(self.toggle_execution)

        # 레이아웃 설정
        layout.addWidget(self.time_label)  # 현재 시간 라벨을 레이아웃에 추가
        layout.addWidget(set_button)
        layout.addWidget(group_set_button)
        layout.addWidget(self.update_button)
        layout.addWidget(QLabel('출 력 창', self))
        layout.addWidget(self.output_text)

        self.setLayout(layout)
        self.resize(600, 600)

    def toggle_execution(self):
        """
        타이머를 시작하거나 정지하는 함수
        """
        if self.update_button.isChecked():
            self.update_button.setText("정 지")
            self.update_data(self.keywords, self.groupkeywords)  # 타이머 시작 전 즉시 데이터 갱신
            self.execution_timer.start(5000)  # 5초마다 실행
        else:
            self.update_button.setText("실 행")
            self.execution_timer.stop()

    def update_time(self):
        """
        현재 시간을 라벨에 표시
        """
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.time_label.setText(f"현재 시간: {current_time}")

    def load_keywords(self):
        """
        각 txt 파일에서 키워드들을 로드
        """
        for i, path in enumerate(self.keyword_paths):
            self.keywords[i] = self.load_file(path)
    
    def load_groupkeywords(self):
        """
        각 txt 파일에서 그룹 키워드들을 로드
        """
        for i, path in enumerate(self.groupkeyword_paths):
            self.groupkeywords[i] = self.load_file(path)

    def load_file(self, path):
        """
        텍스트 파일에서 데이터를 읽어오는 함수
        """
        try:
            with open(path, 'r', encoding='cp949') as file:
                content = file.read().strip()
                return content.split(',') if content else []  # 키워드를 쉼표로 분리하여 리스트로 반환
        except FileNotFoundError:
            return []
        except UnicodeDecodeError:
            try:
                with open(path, 'r', encoding='utf-8') as file:
                    content = file.read().strip()
                    return content.split(',') if content else []  # 키워드를 쉼표로 분리하여 리스트로 반환
            except Exception as e:
                self.output_text.append(f"파일 읽기 오류 발생: {e}")
                return []

    def open_settings_window(self):
        """
        키워드 설정 창을 팝업으로 엽니다.
        """
        self.settings_window = SettingsDialog(self, self.keywords)
        self.settings_window.exec_()
        
    def open_group_settings_window(self):
        """
        그룹 키워드 설정 창을 팝업으로 엽니다.
        """
        self.group_settings_window = GroupSettingsDialog(self, self.groupkeywords)
        self.group_settings_window.exec_()

    def update_data(self, keywords, groupkeywords):
        """
        설정된 키워드를 사용해 데이터를 업데이트
        """
        # Clear the previous output
        self.output_text.clear()

        # 시간 관련 설정
        current_time = datetime.now()
        fromD = current_time.strftime('%Y%m%d')
        toT = current_time.strftime('%H%M00')
        fromT = "000000" if current_time.hour == 0 else (current_time - timedelta(hours=1)).strftime('%H%M00')
        korean_unix_time = int(time.time() * 1000)

        # 일반 키워드 처리
        self.process_keywords(keywords, fromD, fromT, toT, korean_unix_time, "일반")

        # 그룹 키워드 처리
        self.process_group_keywords(groupkeywords, fromD, fromT, toT, korean_unix_time)

    def process_keywords(self, keywords, fromD, fromT, toT, unix_time, label):
        """
        키워드를 처리하고 요청하는 함수
        """
        for i in range(5):
            if keywords[i]:  # 키워드가 설정된 경우에만 URL 요청
                encoded_memo_list = self.encode_memo_list(keywords[i])
                self.request_url(encoded_memo_list, fromD, fromT, toT, unix_time, f"{label} URL{i+1}", keywords[i])

    def process_group_keywords(self, groupkeywords, fromD, fromT, toT, unix_time):
        """
        그룹 키워드 처리를 담당하는 함수
        """
        for i in range(10):
            if groupkeywords[i]:  # 그룹 키워드가 설정된 경우에만 URL 요청
                encoded_memo_list = self.encode_memo_list(groupkeywords[i])
                self.request_group_url(encoded_memo_list, fromD, fromT, toT, unix_time, f"그룹 URL{i+1}", groupkeywords[i])

    def request_group_url(self, encoded_memo_list, fromD, fromT, toT, unix_time, label, group_keywords):
        """
        그룹 키워드를 위한 URL 요청을 처리하는 함수
        """
        url = (f"https://www~~" # 사내 VOC main URL
               f"?err=N&genNm=ALL&branchId=&postOrgId=&pdata=SD&cnslContClCdList=IN&excepdate=&searchSort=0"
               f"&fromD={fromD}&toD={fromD}&fromT={fromT}&toT={toT}&memoList={encoded_memo_list}&style=SEARCH&_={unix_time}")
        
        try:
            response = requests.get(url)
            if response.status_code == 200:
                jsonObjs = response.json()
                sorted_output = self.process_group_response(jsonObjs, group_keywords)
                if sorted_output:
                    self.output_text.append(f"{sorted_output}")
                else:
                    self.output_text.append(f"{label} 출력할 데이터가 없습니다.")
            else:
                self.output_text.append(f"{label} URL 접속 실패: {response.status_code}")
        except Exception as e:
            self.output_text.append(f"{label} 오류 발생: {e}")

    def process_group_response(self, jsonObjs, group_keywords):
        """
        그룹 키워드를 처리하여 합산 결과를 출력하는 함수
        """
        split_keywords = [kw.strip() for kw in group_keywords if kw.strip()]  # 그룹 키워드 리스트 사용
        total_current = 0
        total_comparison = 0
        hour = None  # 시간 값을 저장할 변수

        for i in range(1, len(split_keywords) + 1):
            key = f"totalSub{i}"
            if key in jsonObjs:
                keyword_data = jsonObjs[key]

                # keyword_data가 리스트 형태로 제공되는 것을 전제로 처리
                try:
                    first_element = keyword_data[0][0]  # 첫 번째 그룹의 첫 번째 요소 추출 [14, 1, 1, 2]
                    second_element = keyword_data[0][1]  # 첫 번째 그룹의 두 번째 요소 추출 [15, 8, 8, 4]

                    if len(first_element) >= 4 and len(second_element) >= 4:
                        if hour is None:
                            hour = second_element[0]  # 두 번째 요소의 시간: 15 (모든 키워드에 대해 동일한 시간을 사용)
                        current = second_element[2] + first_element[2]  # 두 번째 요소의 현재 건수 8 + 첫 번째 요소의 현재 건수 1
                        comparison = second_element[3] + first_element[3]  # 두 번째 요소의 비교 건수 4 + 첫 번째 요소의 비교 건수 2
                        total_current += current
                        total_comparison += comparison
                except IndexError:
                    self.output_text.append(f"{split_keywords[i - 1]}: 데이터 형식 오류 (인덱스 오류)")
                except Exception as e:
                    self.output_text.append(f"{split_keywords[i - 1]}: 처리 중 오류 발생: {str(e)}")

        if split_keywords and hour is not None:
            first_keyword = split_keywords[0]  # 그룹 키워드의 첫 번째만 사용
            return f"{first_keyword}: {hour}시, 현재 {total_current}건, 비교 {total_comparison}건"
        else:
            return "그룹 키워드가 없습니다."


    def request_url(self, encoded_memo_list, fromD, fromT, toT, unix_time, label, keywords):
        """
        개별 URL 요청을 처리하는 함수
        """
        url = (f"https://www~~" # 사내 VOC main URL
               f"?err=N&genNm=ALL&branchId=&postOrgId=&pdata=SD&cnslContClCdList=IN&excepdate=&searchSort=0"
               f"&fromD={fromD}&toD={fromD}&fromT={fromT}&toT={toT}&memoList={encoded_memo_list}&style=SEARCH&_={unix_time}")
        
        try:
            response = requests.get(url)
            if response.status_code == 200:
                jsonObjs = response.json()
                sorted_output = self.process_response(jsonObjs, keywords)
                if sorted_output:
                    self.output_text.append(f"{sorted_output}")
                else:
                    self.output_text.append(f"{label} 출력할 데이터가 없습니다.")
            else:
                self.output_text.append(f"{label} URL 접속 실패: {response.status_code}")
        except Exception as e:
            self.output_text.append(f"{label} 오류 발생: {e}")

    def process_response(self, jsonObjs, keywords):
        """
        JSON 응답을 처리하여 출력 문자열을 생성
        """
        split_keywords = [kw.strip() for kw in keywords if kw.strip()]  # 파일에서 읽어온 키워드 리스트 사용

        sorted_output = ""
        for i in range(1, len(split_keywords) + 1):
            key = f"totalSub{i}"
            if key in jsonObjs:
                keyword_label = split_keywords[i - 1]
                keyword_data = jsonObjs[key]

                # keyword_data가 리스트 형태로 제공되는 것을 전제로 처리
                try:
                    # 첫 번째 요소와 두 번째 요소 추출
                    first_element = keyword_data[0][0]  # 첫 번째 그룹의 첫 번째 요소 추출 [14, 1, 1, 2]
                    second_element = keyword_data[0][1]  # 첫 번째 그룹의 두 번째 요소 추출 [15, 8, 8, 4]

                    if len(first_element) >= 4 and len(second_element) >= 4:
                        hour = second_element[0]  # 두 번째 요소의 시간: 15
                        current = second_element[2] + first_element[2]  # 두 번째 요소의 현재 건수 8 + 첫 번째 요소의 현재 건수 1
                        comparison = second_element[3] + first_element[3]  # 두 번째 요소의 비교 건수 4 + 첫 번째 요소의 비교 건수 2
                        
                        sorted_output += f"{keyword_label}: {hour}시, 현재 {current}건, 비교 {comparison}건\n"
                    else:
                        sorted_output += f"{keyword_label}: 데이터 형식 오류 (요소 길이 부족)\n"
                except IndexError:
                    sorted_output += f"{keyword_label}: 데이터 형식 오류 (인덱스 오류)\n"
                except Exception as e:
                    sorted_output += f"{keyword_label}: 처리 중 오류 발생: {str(e)}\n"
            else:
                sorted_output += f"{keyword_label}: 키를 찾을 수 없음\n"

        return sorted_output



    def encode_memo_list(self, keywords):
        """
        키워드 목록을 URL에 사용할 수 있는 URL 인코딩 문자열로 변환
        """
        encoded_keywords = [urllib.parse.quote(keyword.strip()) for keyword in keywords if keyword.strip()]
        return '%2C++'.join(encoded_keywords)

class SettingsDialog(QDialog):
    def __init__(self, parent=None, keywords=[]):
        super().__init__(parent)
        self.parent = parent
        self.setWindowTitle('설 정')
        self.setGeometry(100, 100, 450, 350)
        self.setStyleSheet("background-color: white; color: black;")

        self.title_vars = [QLineEdit(self) for _ in keywords]
        for i, var in enumerate(self.title_vars):
            var.setText(', '.join(keywords[i]))  # 리스트를 문자열로 변환하여 입력 필드에 설정
            var.setFixedWidth(500)

        # 설정 창 레이아웃
        layout = QVBoxLayout()

        # 각 키워드 입력
        for i in range(5):
            layout.addWidget(QLabel(f"{i + 1}. 검색어 입력 [구분자 ,(콤마) 를 사용하여 최대 10개까지 멀티 검색이 가능]", self))
            layout.addWidget(self.title_vars[i])

        # 버튼 설정
        save_button = QPushButton('저 장', self)
        save_button.clicked.connect(self.save_settings)

        close_button = QPushButton('종 료', self)
        close_button.clicked.connect(self.close)

        layout.addWidget(save_button)
        layout.addWidget(close_button)

        self.setLayout(layout)

    def save_settings(self):
        """
        입력된 데이터를 텍스트 파일로 저장
        """
        try:
            # 각 키워드 주소 저장
            for i, var in enumerate(self.title_vars):
                path = self.parent.keyword_paths[i]
                with open(path, 'w', encoding='cp949') as file:
                    file.write(var.text())

            self.parent.output_text.append("설정이 저장되었습니다.")
        except Exception as e:
            self.parent.output_text.append(f"설정 저장 중 오류 발생: {e}")

        self.parent.load_keywords()  # 업데이트된 설정을 로드
        self.close()
        
class GroupSettingsDialog(QDialog):
    def __init__(self, parent=None, groupkeywords=[]):
        super().__init__(parent)
        self.parent = parent
        self.setWindowTitle('그룹 검색어 설정')
        self.setGeometry(100, 100, 450, 350)
        self.setStyleSheet("background-color: white; color: black;")

        self.title_vars = [QLineEdit(self) for _ in groupkeywords]
        for i, var in enumerate(self.title_vars):
            var.setText(', '.join(groupkeywords[i]))  # 리스트를 문자열로 변환하여 입력 필드에 설정
            var.setFixedWidth(500)

        # 설정 창 레이아웃
        layout = QVBoxLayout()

        # 각 그룹 키워드 입력
        for i in range(10):
            layout.addWidget(QLabel(f"{i + 1}. 그룹 검색어 입력 [구분자 ,(콤마) 를 사용하여 최대 10개까지 멀티 검색이 가능]", self))
            layout.addWidget(self.title_vars[i])

        # 버튼 설정
        save_button = QPushButton('저 장', self)
        save_button.clicked.connect(self.save_settings)

        close_button = QPushButton('종 료', self)
        close_button.clicked.connect(self.close)

        layout.addWidget(save_button)
        layout.addWidget(close_button)

        self.setLayout(layout)

    def save_settings(self):
        """
        입력된 데이터를 텍스트 파일로 저장
        """
        try:
            # 각 그룹 키워드 주소 저장
            for i, var in enumerate(self.title_vars):
                path = self.parent.groupkeyword_paths[i]
                with open(path, 'w', encoding='cp949') as file:
                    file.write(var.text())

            self.parent.output_text.append("그룹 설정이 저장되었습니다.")
        except Exception as e:
            self.parent.output_text.append(f"그룹 설정 저장 중 오류 발생: {e}")

        self.parent.load_groupkeywords()  # 업데이트된 그룹 설정을 로드
        self.close()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = KeywordApp()
    ex.show()
    sys.exit(app.exec_())