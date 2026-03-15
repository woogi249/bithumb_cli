# 빗썸 API / WebSocket 구현 현황

공식 문서(apidocs.bithumb.com, content.bithumb.com) 기준으로 CLI 구현 여부를 점검한 결과입니다.

---

## 1. REST API

### 1.1 PUBLIC API (시세: 종목/캔들/체결/현재가/호가)

| 기능 | 메서드/경로 (문서 기준) | CLI 커맨드 | 상태 |
|------|-------------------------|------------|------|
| 마켓 코드 조회 | GET /v1/market/all | `market list-markets` | ✅ 구현 |
| 현재가 | GET /v1/ticker (또는 문서 경로) | `market get-ticker` | ✅ 구현 |
| 호가 | GET /v1/orderbook | `market get-orderbook` | ✅ 구현 |
| 캔들 (분) | GET /v1/candles/minutes/{unit} | `market get-candles` | ✅ 구현 |
| **캔들 (일)** | GET /v1/candles/days 등 | — | ❌ 미구현 |
| 체결 이력 | GET /v1/trades/ticks | `market get-trades` | ✅ 구현 |

### 1.2 PRIVATE API (자산, 주문, 출/입금)

| 기능 | 메서드/경로 (문서 기준) | CLI 커맨드 | 상태 |
|------|-------------------------|------------|------|
| 전체 계좌 조회 | GET /v1/accounts | `account balance` | ✅ 구현 |
| 주문 가능 정보 | GET /v1/orders/chance | `order chance` | ✅ 구현 |
| 주문하기 | POST /v1/orders | `order place` | ✅ 구현 |
| 주문 목록 | GET /v1/orders | `order list` | ✅ 구현 |
| 주문 단건 조회 | GET /v1/order/{uuid} | `order get` | ✅ 구현 |
| 주문 취소 | DELETE /v1/order | `order cancel` | ✅ 구현 |
| 입금 목록/단건 | GET /v1/deposits, GET /v1/deposit/{id} | `deposit list`, `deposit get` | ✅ 구현 |
| 출금 목록/단건 | GET /v1/withdraws, GET /v1/withdraw/{id} | `withdraw list`, `withdraw get` | ✅ 구현 |
| 입출금 현황 / 지갑 상태 | GET /v1/status/wallet 등 | `service status` (alias: `wallet-status`) | ✅ 구현 |
| 출금 가능 정보 | GET /v1/withdraws/chance | `withdraw chance` | ✅ 구현 |
| 원화 입금 리스트 | GET /v1/deposits?currency=KRW | `deposit krw` | ✅ 구현 |

---

## 1.3 Phase 1 API 확인 (Upbit 유사성 보강)

v2.1.5 레퍼런스에서 아래 항목 확인. **문서에서 해당 엔드포인트를 찾지 못해 미지원으로 기록.**

| Upbit 대응 기능 | 빗썸 v2.1.5 문서 확인 | CLI 추가 여부 |
|-----------------|------------------------|----------------|
| market get-orderbook-instruments | 호가 단위/계층 정보 API 미확인 | 미구현 |
| order cancel-all | 전체 주문 일괄 취소 API 미확인 | 미구현 |
| deposit generate-address | 입금 주소 생성 API 미확인 | 미구현 |
| withdraw krw / coin / cancel-coin | 원화·코인 출금 실행/취소 API 미확인 | 미구현 |
| service api-keys | API 키 목록 조회 API 미확인 | 미구현 |

문서에 해당 API가 확인되면 구현 후 위 표와 CLI를 갱신.

---

## 2. WebSocket

문서: [WEBSOCKET - 현재가, 체결, 호가, 내 자산/주문 정보](https://apidocs.bithumb.com/v2.1.5/reference/%EA%B8%B0%EB%B3%B8-%EC%A0%95%EB%B3%B4)

| 타입 | CLI 커맨드 | 상태 |
|------|------------|------|
| 현재가 (Ticker) | `stream ticker` | ✅ 구현 |
| 체결 (Trade) | `stream trade` | ✅ 구현 |
| 호가 (Orderbook) | `stream orderbook` | ✅ 구현 |
| 캔들 | `stream candle` | ✅ 구현 |
| 내 주문 (Private) | `stream my-order` | ✅ 구현 |
| 내 자산 (Private) | `stream my-asset` | ✅ 구현 |
| Snapshot / Realtime 옵션 | (문서 확인 후 CLI 옵션 반영 가능) | — |

**요약: WebSocket stream 타이퍼 구현됨. 연결 URL/구독 포맷은 apidocs.bithumb.com v2.1.5 기준으로 확인·수정 필요.**

---

## 3. 구현 요약

- **REST Public**: 마켓 목록, 현재가, 호가는 구현됨. **캔들(분/일), 체결 이력은 미구현.**
- **REST Private**: 계좌, 주문(가능정보/생성/목록/단건/취소), 입금·출금 목록·단건, 지갑 상태는 구현됨. 출금 가능 정보·원화 입금 리스트 등 문서별 상세 엔드포인트는 미구현 가능.
- **WebSocket**: **전체 미구현** (현재가, 체결, 호가, 내 자산/주문 스트림 없음).

---

## 4. 참고

- 공식 문서: [PUBLIC API](https://apidocs.bithumb.com/reference/%EB%A7%88%EC%BC%93%EC%BD%94%EB%93%9C-%EC%A1%B0%ED%9A%8C), [PRIVATE API](https://apidocs.bithumb.com/reference/%EC%A0%84%EC%B2%B4-%EA%B3%84%EC%A2%8C-%EC%A1%B0%ED%9A%8C), [WEBSOCKET](https://apidocs.bithumb.com/v2.1.5/reference/%EA%B8%B0%EB%B3%B8-%EC%A0%95%EB%B3%B4).
- REST 경로는 v2.1.5 레퍼런스에서 엔드포인트별로 확인 필요(캔들/체결 등 경로가 문서와 다를 수 있음).
