import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import datetime

# 1. 페이지 기본 설정
st.set_page_config(page_title="현장 공구 위치 관리 시스템", layout="wide")
st.title("🛠️ 현장 공구 위치 관리 클라우드 시스템")
st.caption("클라우드와 연동되어 모바일에서 실시간으로 공구 위치를 추적합니다.")

# 2. 구글 스프레드시트 커넥션 초기화
# streamlit-gsheets 라이브러리를 이용하여 실시간 연동
try:
    conn = st.connection("gsheets", type=GSheetsConnection)
    # 구글 시트의 첫 번째 워크시트 데이터 읽기 (기본 10분 캐시를 0초로 설정하여 실시간성 확보)
    df = conn.read(ttl=0)
except Exception as e:
    st.error("구글 스프레드시트 연결에 실패했습니다. `.streamlit/secrets.toml` 설정을 확인해주세요.")
    st.stop()

# 3. 사이드바 - 공구 위치 업데이트 기능
st.sidebar.header("🔄 위치 및 정보 업데이트")

if not df.empty:
    selected_code = st.sidebar.selectbox("변경할 공구 선택", df["공구코드"] + " - " + df["공구명"])
    tool_code = selected_code.split(" - ")[0]

    new_location = st.sidebar.text_input("새로운 위치 입력 (예: 2층 A구역, 창고 등)")
    new_worker = st.sidebar.text_input("담당 작업자 이름")

    if st.sidebar.button("위치 변경 사항 반영"):
        if new_location and new_worker:
            # 해당 공구의 인덱스 확인 후 값 수정
            idx = df[df["공구코드"] == tool_code].index[0]
            df.at[idx, "현재 위치"] = new_location
            df.at[idx, "담당 작업자"] = new_worker
            df.at[idx, "최종 업데이트"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            
            # 구글 스프레드시트에 최종 수정본 덮어쓰기 업데이트
            conn.update(data=df)
            st.success(f"[{tool_code}] 위치가 클라우드에 저장되었습니다.")
            st.rerun()
        else:
            st.error("위치와 담당 작업자를 모두 입력해주세요.")
else:
    st.warning("스프레드시트에 표시할 공구 데이터가 없습니다.")

# 4. 메인 화면 - 실시간 공구 현황 조회
st.subheader("📍 실시간 공구 위치 현황 (Cloud 동기화)")

# 검색 및 필터 기능
search_query = st.text_input("🔍 공구명 또는 위치 검색", "")

if not df.empty:
    filtered_df = df[
        df["공구명"].str.contains(search_query, case=False, na=False) |
        df["현재 위치"].str.contains(search_query, case=False, na=False) |
        df["담당 작업자"].str.contains(search_query, case=False, na=False)
    ]
    # 데이터프레임 시각화
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)
else:
    st.info("데이터가 비어 있습니다.")

# 5. 신규 공구 등록 기능
with st.expander("➕ 신규 공구 추가 등록"):
    with st.form("new_tool_form", clear_on_submit=True):
        new_code = st.text_input("공구 코드 (예: T006)")
        new_name = st.text_input("공구 명칭")
        init_loc = st.text_input("초기 보관 위치", value="중앙 자재창고")
        init_worker = st.text_input("초기 관리자", value="관리자")
        
        submit_btn = st.form_submit_button("공구 등록")
        if submit_btn:
            if new_code and new_name:
                new_row = pd.DataFrame([{
                    "공구코드": new_code,
                    "공구명": new_name,
                    "현재 위치": init_loc,
                    "담당 작업자": init_worker,
                    "최종 업데이트": datetime.now().strftime("%Y-%m-%d %H:%M")
                }])
                updated_df = pd.concat([df, new_row], ignore_index=True)
                # 구글 시트에 데이터 추가 저장
                conn.update(data=updated_df)
                st.success(f"새로운 공구 [{new_name}] 등록이 완료되었습니다.")
                st.rerun()
            else:
                st.error("공구 코드와 명칭은 필수 입력 사항입니다.")