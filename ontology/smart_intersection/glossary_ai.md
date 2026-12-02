# 스마트교차로 AI 용어집 (온톨로지 v2)

원본은 `ontology/smart_intersection/ontology.yaml`입니다. 이 문서는 AI에게 그대로 넣는 요약본입니다. 조회는 Dipper store(`.dipper/traffic_volume.duckdb`)의 `onto_v2` 스키마 뷰로 합니다.

## 1. 계층

교차로 → 방향(접근로) → 좌/직/우(회전). 카메라는 교차로와 방향에 붙습니다.

| 민호님 말 | 온톨로지 | DB 테이블(회사 DB CRSRD) | store 뷰 | 기계 키 | 사람이 읽는 키 |
|---|---|---|---|---|---|
| 교차로 | Intersection | M_CRSRD_INF | `onto_v2.v_intersection` | `NODE_ID` | 교차로명(CRSRD_NM) |
| 방향 | Approach(접근로) | M_CRSRD_ACSR_INF | `onto_v2.v_approach`, 조인용 `onto_v2.v_approach_key` | `NODE_ID:ACSR_ID` | `<교차로명> 북(남향)` |
| 좌/직/우 | Movement(회전) | M_CRSRD_DRCT_INF | `onto_v2.v_movement` | `NODE_ID:ACSR_ID:DRCT_CD` | `<교차로명> 북(남향) 좌` |
| 차로 | Lane | M_CRSRD_LANE_INF | `onto_v2.v_lane` | NODE_ID, ACSR_ID, DRCT_CD, LANE_NO, AREA_SEQNO | - |
| 카메라 | Camera | M_CMR_INF | `onto_v2.v_camera`, 접근로별 목록 `onto_v2.v_approach_camera` | `CMR_ID` | `<교차로명> 북(남향) 카메라 <CMR_ID>` |
| 수집 카메라 | CollectionCamera | 민호님 엑셀(민호님_첨부_1202.xlsx) → `onto_v2.m_camera_its` | 접근로별 `onto_v2.v_approach_collection_camera` | `ITS_CAMERA_ID`(예 TM001CR01E), DB 키는 `CMR_ID` | `<교차로명> 북(남향) 수집 카메라 <ITS ID>` |
| 신호 제어기 | SignalController | M_CRSRD_SGNL_INF | `onto_v2.v_signal_controller` | `SGNL_CTRL_ID` | - |
| 신호값(주기·녹색) | ApproachSignalPlan | M_CRSRD_ACSR_SGNL_CNDT | `onto_v2.v_approach_signal` | `NODE_ID:ACSR_ID` | `<교차로명> 북(남향)` |
| 코드 | Code | M_CD_INF, M_CD_GRP_INF | `onto_v2.v_code` | GRP_CD, CD | - |

## 2. 꼭 지킬 것

1. **'방향'이라는 말이 둘입니다.** 민호님의 '방향'(예: 북(남향))은 접근로(ACSR)입니다. DB의 '교차로 방향'(DRCT_CD)은 좌/직/우입니다.
2. **방향 표기는 `북(남향)`** 입니다. 앞은 진입 위치, 괄호 안은 진행 방향이고, 진행 방향은 늘 진입 위치의 반대입니다. 공백 없이 씁니다. 동북→북동, 동남→남동, 서남→남서, 서북→북서로 맞춥니다.
3. 진입 위치는 `ACSR_NM`에서 읽습니다(뷰의 `position_bearing`). `ACSR_DRCT` 코드는 키로 쓰지 않습니다(56행이 다름).
4. `ACSR_ID`(ACSR000001 등)는 교차로 안에서만 유일합니다. 늘 `NODE_ID`와 함께 씁니다.
5. 이름은 키가 아닙니다. 사람이 읽는 키로 대상을 찾은 뒤, 조인은 기계 키로 합니다.
6. 좌/직/우 코드: 01 좌회전, 02 직진, 03 우회전, 04 유턴, 05 직우. 마스터에는 01~04만 있습니다. 측정 테이블에서는 `DRCT_CD IN ('01','02','03','04','05')`로 거릅니다.
7. 카메라는 `M_CMR_INF.NODE_ID`와 `ACSR_ID`로 교차로와 방향에 잇습니다. **교통량 수집 카메라는 민호님 엑셀의 CR(카메라유형 '교차로') 카메라입니다**(`m_camera_its.is_collection = true`, 접근로별 `v_approach_collection_camera`). 이름에 4K가 있어도 CR이면 포함하고, 가상·과포화 카메라와 엑셀에 없는 카메라는 뺍니다. 이름의 `-교-`(`v_camera.name_has_gyo`)로 고르지 않습니다(민호님 확인 2026-12-02 15:14/15:22). 4K·교·가상 카메라의 역할은 정하지 않습니다(역할 구분 안 함). 접근로별로 걸린 카메라를 모두 적으려면 `v_approach_camera`를 씁니다. 형식: `<교차로명> 동(서향) = 카메라 A, B`.
8. **`M_CRSRD_SGNL_CMR_MC`는 쓰지 않습니다**(사용 안 함, 민호님 결정 2026-11-26).
9. 차로 테이블의 `DRCT_CD`는 `M_CD_INF`의 `GRP_CD='DRCT_CD'` 코드표로 읽습니다: 01 좌회전, 02 직진, 03 우회전, 04 유턴, 05 직우. **01~05만 유효하고 06~10은 무시합니다(민호님 결정 2026-11-26).** `v_lane`에는 01~05만 있고(`lane_drct_cd`, `lane_drct_nm`), 마스터 행은 지우지 않았습니다.
10. 남부천신협앞(BC002N0275)의 ACSR000002는 실제로는 없는 접근로입니다. 유효 접근로는 북(남향)과 남(북향) 두 개뿐이고, ACSR000002는 유효 뷰에서 뺐습니다(`v_excluded_approach`, 아래 '3-1. 예외·데이터 품질 메모').
11. 신호 제어기 키: `SGNL_CTRL_ID = 'SGNLC' + SGNL_CRSRD_NO(5자리)`.
12. store의 신호 조건은 적재 시점(2026-11-26 08:53 KST) 값입니다. 최신값과 시간별 이력은 회사 DB(`M_CRSRD_ACSR_SGNL_CNDT`, `L_KHCM_CRSRD_ACSR_SGNL_CNDT_15MI/1HH`)에 있습니다.
13. LOS 값은 등급입니다(단위가 아님).
14. `RING_DRCT_CD`(신호 이력 링 방향 코드)는 온톨로지에서 제외합니다. 쓰지 않습니다.

## 3. 미확인 (추정해서 답하지 않음)

현재 미확인 항목은 없습니다(2026-11-26 모두 결정). `onto_v2.v_unconfirmed`는 비어 있습니다. 새로 모르는 것이 생기면 추정하지 말고 여기에 적습니다.

### 결정된 항목 (2026-11-26, 민호님)

| 항목 | 결정 |
|---|---|
| LOS | 값은 등급(단위 아님) |
| RING_DRCT_CD | 온톨로지에서 제외 |
| 카메라 4K·교·가상 | 역할 구분 안 함. 접근로별로 카메라를 모두 나열(`v_approach_camera`) |
| M_CRSRD_SGNL_CMR_MC | 쓰지 않음 |
| 차로 DRCT_CD | M_CD_INF `DRCT_CD` 코드표(01~05)로 이름. 06~10은 무시 |
| 남부천신협앞 ACSR000002 | 실제로는 없는 접근로. 유효 뷰에서 제외(아래 3-1) |
| 수집 카메라 기준 (2026-12-02) | 엑셀 CR 카메라. 4K 포함, 가상·과포화·엑셀에 없는 카메라 제외. 접근로는 CAM_DESP_WEB 매칭(K2) |
| 수집 카메라 2대 접근로 (2026-12-02) | 12곳 모두 두 대 다 수집 카메라. 매핑 테이블 `m_camera_its`는 1,476대 전부, `is_collection`으로 구분(1,038/438) |
| TM306CR04W / 접근로 없는 CR 3대 (2026-12-02 15:36) | TM306CR04W는 마스터에 없어도 수집으로 둠. TM249CR01N, TM308CR01N, TM599CR01N은 접근로에 붙이지 않고 그대로 둠 |

출처·시각은 `ontology.yaml`의 `decisions`에 있습니다.

## 3-1. 예외·데이터 품질 메모

**남부천신협앞(BC002N0275) ACSR000002: 실제로는 없는 접근로**

- 유효 접근로는 ACSR000001 북(남향), ACSR000003 남(북향) 두 개뿐입니다.
- 회사 DB에 남아 있는 행: 접근로 2행(`남부천신협앞-동(서향)`, `남부천신협앞-서(동향)`, 같은 키), 회전 4행(DRCT_CD 01~04, 어느 접근로 행 것인지 구분 불가), 신호 조건 1행. 카메라 0대, 차로 0행.
- 처리: 마스터 행은 지우지 않고 유효 뷰(v_approach, v_approach_key, v_movement, v_lane, v_approach_signal, v_approach_camera, v_intersection의 approach_count)에서 뺐습니다. 회전·신호 행은 다른 접근로로 옮기지 않았습니다. 제외 목록은 `onto_v2.v_excluded_approach`(views.sql).
- 확정: 접근로 2행(동(서향)·서(동향)), 회전 4행, 신호 조건 1행을 모두 유효 뷰에서 빼고 북(남향)·남(북향)으로 옮기지 않으며 이 메모에만 남깁니다(민호님 2026-11-26 15:56 "승인").
- 근거: 민호님 2026-11-26 15:47 "남부천신협앞은 남(북향), 북(남향)밖에 없어 이거 두개만 인정하고 서부분은 없다고 따로 기록해"
- 원본은 `ontology.yaml`의 `data_quality_exceptions`.

**카메라가 없는 접근로 (접근로는 실제로 있고 유효 뷰에 남김)**

- 부천여중사거리 북(남향)(BC002N0274 / ACSR000001): 카메라 없음.
- 역곡남부역삼거리 북(남향)(BC001N0071 / ACSR000004): 카메라 없음.
- 근거: 민호님 2026-11-26 16:52 "부천여중사거리-북(남향), 역곡남부역삼거리-북(남향) 또한 카메라가 없다. 이를 기록하라"
- 규칙(AI용): `v_approach_camera.camera_count`가 0인 접근로는 `camera_note`로 구분합니다. `camera_note`가 '카메라 없음(민호님 확인 2026-11-26)'이면 실제로 카메라가 없는 것이고, 0인데 `camera_note`가 NULL이면 누락인지 실제로 없는 것인지 확인되지 않았으므로 단정하지 말고 그렇게 답합니다.

**실제로 없는 방향이 있는 교차로 (접근로 3개가 정상)**

- 도약삼거리(BC002N0207): 북 접근로가 없습니다. DB 접근로는 서(동향) ACSR000001, 동(서향) ACSR000002, 남(북향) ACSR000003 세 개입니다.
- 여월휴먼시아1단지입구삼거리(BC001N0056): 서북 접근로가 없습니다. DB 접근로는 동(서향) ACSR000001, 남(북향) ACSR000002, 서(동향) ACSR000003 세 개입니다.
- 근거: 민호님 2026-11-27 17:15 "도약삼거리-북은 없어 그리고 여월도 서북 없어"
- 규칙(AI용): 이 두 교차로에서 없는 방향의 접근로가 없는 것은 정상입니다(누락 아님). 카메라 이름에 북(상행)이나 서북 같은 방향이 있어도 그 이름으로 접근로를 만들거나 추정하지 않습니다. `v_intersection.intersection_note`에 표시되어 있습니다.
- 이 두 교차로의 '없는 방향' 카메라는 민호님 결정으로 처리했습니다(아래 '카메라 예외').

**카메라 예외 (목록은 `onto_v2.v_camera_exception`)**

- 도약삼거리(BC002N0207) 카메라 `BC002P1061`(`308.도약3R-④-교-북(상행)`): 북 접근로가 없어 정보가 필요 없습니다. 카메라 뷰(`v_camera`, `v_approach_camera`, `v_intersection.camera_count`)에서 뺐습니다. 마스터 행은 지우지 않았습니다(민호님 2026-11-27 17:40).
- 여월휴먼시아1단지입구삼거리(BC001N0056) 카메라 `BC001P0198`: 이름은 '교-서북'이지만 실제로는 서(동향) ACSR000003 접근로의 카메라입니다(민호님 확인 2026-11-27 17:42). 연결을 그대로 유지합니다. 서(동향) 접근로의 카메라는 이 1대입니다.
- 규칙(AI용): 카메라 이름의 북·서북만 보고 접근로를 만들거나 연결을 바꾸지 않습니다. `BC002P1061`은 카메라 목록에 넣지 않습니다.
- 근거: 민호님 2026-11-27 17:40 "도약삼거리 '교-북' 카메라 정보 필요없으니 지우고, 여월 '교-서북' 카메라는 서쪽 접근로(ACSR000003)에 연결되지 않게" / 17:42 "아 그럼 서(동향)에는 저 카메라가 연결되어 있나보다 맞아!"
- 원본은 `ontology.yaml`의 `data_quality_exceptions`(type approach_not_exist).

**수집 카메라 (민호님 확인 2026-12-02 15:14/15:22)**

- 기준: 엑셀 `민호님_첨부_1202.xlsx`의 카메라유형 '교차로'(CR) 1,038대. 이 중 접근로(K2)에 붙는 것은 1,035대이고, K2가 빈 3대(TM249CR01N, TM308CR01N, TM599CR01N)는 '교차로내 방향없음'이라 접근로에 붙이지 않습니다(민호님 확인 2026-12-02 15:36).
- 접근로별: 1대 1,011곳, 2대 12곳(`multi_camera_flag = true`, 두 대 모두 수집), 0대 7곳. 0대 접근로는 `collection_note`에 사유가 있습니다(부천여중사거리 북(남향), 역곡남부역삼거리 북(남향)은 '카메라 없음' 확인분).
- `m_camera_its`는 엑셀 1,476대 전부(교차로 1,038, 과포화 149, 도로구간 289). 수집 여부는 `is_collection`으로만 판단합니다.
- 주의: CR `TM306CR04W`(cmr_id BC002P1110)는 카메라 마스터 `m_cmr_inf`에 없어도 수집 카메라로 둡니다(민호님 확인 2026-12-02 15:36, `not_in_master_count`). CR 14대는 K2와 K3 접근로가 다르며 K2를 따릅니다(`k3_mismatch_count`).
- 규칙(AI용): '교통량 카메라', '수집 카메라'를 물으면 `v_approach_collection_camera`(또는 `m_camera_its WHERE is_collection`)를 씁니다. 2대 접근로에서 한 대를 고르지 않습니다. 가상·과포화·도로구간 카메라는 수집 카메라로 답하지 않습니다.

## 4. 뷰 컬럼 요약

- `v_approach`: node_id, acsr_id, approach_key, crsrd_nm, position_bearing(진입 위치), heading_bearing(진행 방향), direction_label(`북(남향)`), human_key, heading_matches_name, acsr_nm, acsr_drct, acsr_drct_nm, lane_qnty, key_rows, key_status
- `v_approach_key`: 키당 1행. 중복 키는 표시값이 NULL이고 key_status가 '미확인: 접근로 중복 키'
- `v_movement`: movement_key, direction_label, movement_nm, movement_short(좌/직/우/유턴/직우), human_key, key_status
- `v_camera`: cmr_id, cmr_nm, node_id, crsrd_nm, acsr_id, approach_key, direction_label, human_key, cmr_no, use_yn, ovr_stt_yn, vrtl_cmr_yn, name_has_gyo, name_token_before_last, camera_role_status('역할 구분 안 함'), link_status. 제외 카메라(BC002P1061)는 없음
- `v_camera_exception`: 카메라 예외 목록(cmr_id, cmr_nm, node_id, action(exclude), reason, source)
- `v_approach_camera`: 접근로 키당 1행. node_id, acsr_id, approach_key, crsrd_nm, direction_label, human_key, camera_count, gyo_camera_count, camera_ids, camera_names, key_status, camera_note(카메라 없음으로 확인된 접근로만 표시, 나머지 NULL)
- `m_camera_its`(테이블): its_camera_id, cmr_id, cmr_id_source, its_type, its_type_group(교차로/과포화/도로구간), is_collection, node_id, acsr_id(K2), acsr_id_camera(K3), match_status, id_status, source, source_date. 접속 정보 컬럼 없음
- `v_approach_collection_camera`: 접근로 키당 1행. node_id, acsr_id, approach_key, crsrd_nm, direction_label, human_key, collection_camera_count, collection_its_ids, collection_cmr_ids, multi_camera_flag(2대, 두 대 모두 수집), collection_basis, collection_status, k3_mismatch_count, not_in_master_count, key_status, collection_note(0대 사유)
- `v_lane`: node_id, acsr_id, lane_drct_cd(01~05), lane_drct_nm, lane_drct_short, lane_no, area_seqno, crsrd_nm, direction_label, key_status
- `v_approach_signal`: cycl, grn_tm, ylw_tm, pdst_grn_tm, itrs_offs, lftrn_form(_nm), lftrn_grn_tm, lftrn_ylw_tm, stlf_grn_tm, stlf_ylw_tm, key_status
- `v_intersection`: node_id, crsrd_nm, sgnl_crsrd_no, sgnl_ctrl_id, approach_count, camera_count, intersection_note(실제로 없는 방향이 있는 교차로만 표시, 나머지 NULL)
- `v_signal_controller`: sgnl_ctrl_id, node_id, crsrd_nm, id_rule_ok
- `v_excluded_approach`: 유효 뷰에서 뺀 없는 접근로 목록(node_id, acsr_id, crsrd_nm, reason, excluded_rows, source)
- `v_code`, `v_bearing`, `v_unconfirmed`(현재 비어 있음)

## 5. 질문 예시와 SQL 틀

- "<교차로명>의 방향 목록": `SELECT direction_label, approach_key FROM onto_v2.v_approach_key WHERE crsrd_nm = '<교차로명>' ORDER BY acsr_id;`
- "<교차로명> 북(남향) 좌회전의 키": `SELECT movement_key FROM onto_v2.v_movement WHERE crsrd_nm = '<교차로명>' AND direction_label = '북(남향)' AND drct_cd = '01';`
- "<교차로명> 북(남향)의 교통량 수집 카메라": `SELECT collection_its_ids, collection_cmr_ids, collection_status FROM onto_v2.v_approach_collection_camera WHERE crsrd_nm = '<교차로명>' AND direction_label = '북(남향)';`
- "<교차로명> 방향별 카메라 전부": `SELECT direction_label, camera_count, camera_names FROM onto_v2.v_approach_camera WHERE crsrd_nm = '<교차로명>' ORDER BY acsr_id;`
- "<교차로명> 방향별 주기·녹색 시간": `SELECT direction_label, cycl, grn_tm, lftrn_grn_tm FROM onto_v2.v_approach_signal WHERE crsrd_nm = '<교차로명>';`
- 교통량은 측정 테이블(`S_CRSRD_DRCT_TRF_*` 등)을 `NODE_ID, ACSR_ID, DRCT_CD`로 `v_movement`에 잇습니다.

## 6. 개수 (2026-11-26 확인)

교차로 286, 방향 마스터 1,032행(키 1,031, 유효 뷰 1,030), 좌/직/우 마스터 4,122(유효 뷰 4,118), 차로 2,709(v_lane은 06~10을 뺀 2,347), 카메라 마스터 1,344(v_camera 1,343, 접근로에 연결 1,338, v_approach_camera 1,030행), 신호 제어기 286, 방향 신호 조건 1,033(유효 뷰 1,032), 코드 136(그룹 22). 수집 카메라(2026-12-02): m_camera_its 1,476(수집 1,038 / 비수집 438), v_approach_collection_camera 1,030행(수집 카메라 합 1,035, 1대 1,011곳·2대 12곳·0대 7곳).
