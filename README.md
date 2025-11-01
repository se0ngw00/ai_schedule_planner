# 🗓️ AI 일정 플래너 (Smart Schedule Planner with Google Maps)

## 📘 프로젝트 개요
사용자가 자연어로 입력한 일정을 기반으로, 
AI(Gemini)가 시간과 장소를 인식하고 Google Maps API를 이용해 
이동 거리 및 소요 시간을 계산해주는 일정 자동화 서비스입니다.

---

## ⚙️ 개발 환경
- **OS**: Ubuntu 22.04 (192.168.16.161) 
- **Python:** 3.10
- **Framework:** Streamlit 
- **API:**
  - Google Gemini 1.5 Flash 
  - Google Maps Distance Matrix API 

---

## 📁 폴더 구조
ai_schedule_planner/
┣ app.py
┣ requirements.txt
┣ .env
┗ README.md



---

## 실행 방법

### 1. 패키지 설치
```bash
pip install -r requirements.txt

### 2. 환경 변수 설정 (.env)
GEMINI_API_KEY=당신의_Gemini_API_KEY
MAPS_API_KEY=당신의_Google_Maps_API_KEY



### 3. 실행
streamlit run app.py


### 4. 접속
http://192.168.16.161:8501


