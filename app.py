import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import datetime

# 1. 페이지 기본 설정 및 모바일 최적화
st.set_page_config(page_title="현장 공구 위치 관리 시스템", layout="wide")
st.title("🛠️ 현장 공구 위치 관리 클라우드 시스템")
st.caption("새로운 데이터 구조가 반영되어 클라우드와 실시간 동기화됩니다.")

# 2. 구글 스프레드시트 커넥션 초기화
try:
    conn = st.connection("gsheets", type=GSheetsConnection)
    # 실시간성 확보를 위해 캐시를 0초로 설정
    df = conn.read(ttl=0)
    
    # 결측치 방지 및 데이터프레임 초기화
    if df is None or df.empty:
        df = pd.DataFrame(columns=["공구명", "공구코드", "상태", "사용자", "불출자", "위치", "최종 업데이트"])
except Exception as e:
    st.error(f"구글 스프레드시트 연결 실패: {e}")
    st.info(".streamlit/secrets.toml 설정 및 구글 시트 공유 권한(편집자)을 확인해주세요.")
    st.stop()

# 3. 사이드바 - 공구 위치 및 상태 업데이트 기능
st.sidebar.header("🔄 정보 업데이트")

if not df.empty:
    # 작업자가 선택하기 편하도록 공구코드와 공구명을 매칭
    df["공구코드"] = df["공구코드"].astype(str)
    df["공구명"] = df["공구명"].astype(str)
    
    selected_tool = st.sidebar.selectbox("변경할 공구 선택", df["공구코드"] + " - " + df["공구명"])
    tool_code = selected_tool.split(" - ")[0]

    # 새로운 변경 항목 레이아웃
    new_status = st.sidebar.selectbox("현재 상태 선택", ["사용중", "대기중", "수리필요", "분실"])
    new_user = st.sidebar.text_input("실제 사용자 이름")
    new_dispatcher = st.sidebar.text_input("불출자 (지급 담당자)")
    new_location = st.sidebar.text_input("상세 위치 (예: 2층 A구역)")

    if st.sidebar.button("변경 사항 클라우드 저장"):
        if new_user and new_dispatcher and new_location:
            # 선택한 공구의 인덱스 매핑 후 값 수정
            idx = df[df["공구코드"] == tool_code].index[0]
            
            df.at[idx, "상태"] = new_status
            df.at[idx, "사용자"] = new_user
            df.at[idx, "불출자"] = new_dispatcher
            df.at[idx, "위치"] = new_location
            df.at[idx, "최종 업데이트"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            
            # 구글 스프레드시트에 최종 수정본 업데이트
            conn.update(data=df)
            st.success(f"[{tool_code}] 공구 정보가 정상적으로 업데이트되었습니다.")
            st.rerun()
        else:
            st.error("사용자, 불출자, 위치 정보를 모두 입력해주세요.")
else:
    st.warning("스프레드시트에 조회할 공구 데이터가 없습니다.")

# 4. 메인 화면 - 실시간 공구 현황 조회 (작업 지침: 표 미사용)
st.subheader("📍 실시간 공구 현황 목록")

# 검색 및 필터 기능
search_query = st.text_input("🔍 공구명, 코드, 사용자, 위치 통합 검색", "")

if not df.empty:
    # 문자열 검색 시 결측치 에러 방지 처리
    filtered_df = df[
        df["공구명"].astype(str).str.contains(search_query, case=False, na=False) |
        df["공구코드"].astype(str).str.contains(search_query, case=False, na=False) |
        df["사용자"].astype(str).str.contains(search_query, case=False, na=False) |
        df["위치"].astype(str).str.contains(search_query, case=False, na=False)
    ]
    
    # 표(Table) 대신 모바일 최적화용 개별 텍스트 블록으로 정보 시각화
    for index, row in filtered_df.iterrows():
        st.markdown(f"### 📦 [{row['공구코드']}] {row['공구명']}")
        st.markdown(f"• **현재 상태:** `{row['상태']}`")
        st.markdown(f"• **위치:** {row['위치']}")
        st.markdown(f"• **사용자 (불출자):** {row['사용자']} ({row['불출자']})")
        st.markdown(f"• **최종 업데이트:** {row['최종 업데이트']}")
        st.markdown("---")
else:
    st.info("현재 등록된 공구 데이터가 없습니다. 아래 메뉴에서 신규 공구를 등록하세요.")

# 5. 신규 공구 등록 기능
with st.expander("➕ 신규 공구 추가 등록"):
    with st.form("new_tool_form", clear_on_submit=True):
        add_name = st.text_input("공구 명칭")
        add_code = st.text_input("공구 코드 (예: T006)")
        add_status = st.selectbox("초기 상태", ["대기중", "사용중"])
        add_user = st.text_input("초기 사용자", value="미지정")
        add_dispatcher = st.text_input("초기 불출자", value="관리자")
        add_location = st.text_input("초기 보관 위치", value="중앙 자재창고")
        
        submit_btn = st.form_submit_button("신규 공구 등록")
        if submit_btn:
            if add_name and add_code:
                # 새로운 구조에 맞춘 데이터프레임 생성
                new_row = pd.DataFrame([{
                    "공구명": add_name,
                    "공구코드": add_code,
                    "상태": add_status,
                    "사용자": add_user,
                    "불출자": add_dispatcher,
                    "위치": add_location,
                    "최종 업데이트": datetime.now().strftime("%Y-%m-%d %H:%M")
                }])
                updated_df = pd.concat([df, new_row], ignore_index=True)
                
                # 구글 시트에 업데이트 반영
                conn.update(data=updated_df)
                st.success(f"새로운 공구 [{add_name}] 등록이 완료되었습니다.")
                st.rerun()
            else:
                st.error("공구 명칭과 공구 코드는 필수 입력 사항입니다.")
