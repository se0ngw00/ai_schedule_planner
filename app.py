import streamlit as st
import google.generativeai as genai
import requests
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta

# -------------------------------------------------
# 1️⃣ 환경 변수 로드
# -------------------------------------------------
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
MAPS_API_KEY = os.getenv("MAPS_API_KEY")

# -------------------------------------------------
# 2️⃣ Streamlit 설정
# -------------------------------------------------
st.set_page_config(page_title="AI 일정 플래너", page_icon="🗓️")
st.title("🗓️ AI 일정 플래너 (Smart Transit Planner)")
st.caption("AI가 자연어 일정을 분석해, 이동 경로와 버스·지하철 정보를 자동 안내합니다.")
st.write("예: 지금은 서울역이고 6시까지 강남역 가고 9시까지 여의도공원 가야 해")

user_input = st.text_area("오늘의 일정 입력", "")

# -------------------------------------------------
# 3️⃣ 주소 → 좌표 변환
# -------------------------------------------------
def geocode_address(address):
    """주소를 좌표로 변환 (전국 지원, 한국어 출력)"""
    url = f"https://maps.googleapis.com/maps/api/geocode/json?address={address}&language=ko&key={MAPS_API_KEY}"
    res = requests.get(url).json()
    if res.get("status") == "OK" and res.get("results"):
        r = res["results"][0]
        formatted = r["formatted_address"]
        loc = r["geometry"]["location"]
        return f"{loc['lat']},{loc['lng']}", formatted

    # 2차 시도
    url = f"https://maps.googleapis.com/maps/api/geocode/json?address=대한민국 {address}&language=ko&key={MAPS_API_KEY}"
    res = requests.get(url).json()
    if res.get("status") == "OK" and res.get("results"):
        r = res["results"][0]
        formatted = r["formatted_address"]
        loc = r["geometry"]["location"]
        return f"{loc['lat']},{loc['lng']}", formatted
    return None, None

# -------------------------------------------------
# 4️⃣ 대중교통 상세 경로
# -------------------------------------------------
def get_transit_details(origin, destination):
    """버스/지하철 + 도보 단계별 안내"""
    url = (
        f"https://maps.googleapis.com/maps/api/directions/json?"
        f"origin={origin}&destination={destination}&mode=transit&language=ko&key={MAPS_API_KEY}"
    )
    res = requests.get(url).json()
    if not res.get("routes"):
        url = (
            f"https://maps.googleapis.com/maps/api/directions/json?"
            f"origin={origin}&destination={destination}&mode=walking&language=ko&key={MAPS_API_KEY}"
        )
        res = requests.get(url).json()
        if not res.get("routes"):
            return "경로를 찾을 수 없습니다.", "확인 불가", "확인 불가"

    leg = res["routes"][0]["legs"][0]
    total_time = leg["duration"]["text"]
    total_distance = leg["distance"]["text"]

    details = []
    for step in leg["steps"]:
        mode = step["travel_mode"]
        if mode == "WALKING":
            details.append(f"🚶‍♂️ {step['html_instructions']} ({step['distance']['text']})")
        elif mode == "TRANSIT":
            t = step["transit_details"]
            dep = t["departure_stop"]["name"]
            arr = t["arrival_stop"]["name"]
            dep_time = t["departure_time"]["text"]
            arr_time = t["arrival_time"]["text"]
            line = t["line"]
            vehicle = line["vehicle"]["type"]
            name = line.get("short_name", line["name"])
            stops = t["num_stops"]

            if vehicle == "BUS":
                details.append(
                    f"🚌 {dep}에서 {name}번 버스 탑승 ({dep_time}) → {arr} 하차 ({arr_time}, {stops} 정류장 이동)"
                )
            elif vehicle == "SUBWAY":
                details.append(
                    f"🚇 {dep}에서 {line['name']} 탑승 ({dep_time}) → {arr} 하차 ({arr_time}, {stops}역 이동)"
                )

    return "\n".join(details), total_time, total_distance

# -------------------------------------------------
# 5️⃣ 시간 계산 유틸리티
# -------------------------------------------------
def parse_time_str(t_str):
    try:
        return datetime.strptime(t_str, "%H:%M")
    except Exception:
        return None

def add_minutes(time_obj, duration_text, reverse=False):
    """'1시간 30분'을 datetime으로 더하거나 뺌"""
    if time_obj is None:
        return None
    mins = 0
    if "시간" in duration_text:
        parts = duration_text.split("시간")
        hour = int(parts[0])
        mins += hour * 60
        if len(parts) > 1 and "분" in parts[1]:
            mins += int(parts[1].replace("분", "").strip())
    elif "분" in duration_text:
        mins += int(duration_text.replace("분", "").strip())
    return time_obj - timedelta(minutes=mins) if reverse else time_obj + timedelta(minutes=mins)

# -------------------------------------------------
# 6️⃣ 메인 실행
# -------------------------------------------------
if st.button("🧭 일정 생성하기"):
    if not user_input.strip():
        st.warning("일정을 입력해주세요.")
    else:
        try:
            now = datetime.now().strftime("%H:%M")

            prompt = f"""
            현재 시각은 {now}입니다.
            사용자가 입력한 일정 "{user_input}"을 분석해서
            시간 순서대로 장소를 나열하고,
            각 일정의 시간과 장소를 'HH:MM 장소명' 형태로 정리해주세요.
            예시 출력: {now} 서울역, 18:00 강남역, 21:00 여의도공원
            """
            model = genai.GenerativeModel(model_name="models/gemini-2.5-flash")
            response = model.generate_content(prompt)
            extracted = response.text.strip()

            st.subheader("📍 인식된 일정")
            st.write(extracted)

            lines = [line.strip() for line in extracted.split(",")]
            origin = None
            prev_time = None

            st.subheader("🚍 이동 일정표 (대중교통 + 도보 자동 안내)")

            for line in lines:
                if " " not in line:
                    continue

                time, dest = line.split(" ", 1)
                dest_coord, dest_fmt = geocode_address(dest)

                if origin is None:
                    st.write(f"🕒 현재({now}) → {dest_fmt or dest} (출발지)")
                    origin = dest
                    prev_time = parse_time_str(now)
                    continue

                start_coord, start_fmt = geocode_address(origin)
                if not (start_coord and dest_coord):
                    st.error(f"❌ 위치 인식 실패: {origin} → {dest}")
                    continue

                route_text, duration, distance = get_transit_details(start_coord, dest_coord)
                current_time_obj = parse_time_str(time)

                # 🧩 예외 처리 추가: NoneType 방지
                if current_time_obj is None:
                    current_time_obj = parse_time_str(now)

                if "까지" in user_input or "까지" in line:
                    arrival_time = current_time_obj or parse_time_str(now)
                    departure_time = add_minutes(arrival_time, duration, reverse=True)
                else:
                    departure_time = current_time_obj or parse_time_str(now)
                    arrival_time = add_minutes(departure_time, duration)

                dep_str = departure_time.strftime("%H:%M") if departure_time else "?"
                arr_str = arrival_time.strftime("%H:%M") if arrival_time else "?"

                st.markdown(
                    f"🕒 **{dep_str} 출발 → {dest_fmt or dest}** ({duration}, {distance}) ➜ **도착 예상 {arr_str}**"
                )
                st.text(route_text)

                origin = dest
                prev_time = arrival_time

        except Exception as e:
            st.error(f"⚠️ 오류 발생: {e}")
