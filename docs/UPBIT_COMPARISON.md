# Upbit CLI vs Bithumb CLI 비교

업비트와 **완전히 같은지** 확인한 결과입니다. API/플랫폼 제약으로 동일 구현이 불가한 항목은 별도 표시합니다.

---

## 1. 타이퍼·커맨드 구조

| 영역 | Upbit | Bithumb | 동일 여부 |
|------|--------|---------|-----------|
| **market** | list-markets, get-ticker, get-orderbook, **get-orderbook-instruments**, get-trades, get-candles | list-markets, get-ticker, get-orderbook, get-candles, get-trades | ❌ get-orderbook-instruments 없음 (빗썸 API 미확인) |
| **account** | balance | balance | ✅ |
| **order** | chance, place, list, get, cancel, **cancel-all** | chance, place, list, get, cancel | ❌ cancel-all 없음 (빗썸 API 미확인) |
| **deposit** | list, get, **generate-address**, krw | krw, list, get | ❌ generate-address 없음 (빗썸 API 미확인). 서브커맨드 순서만 다름 |
| **withdraw** | list, get, **krw**, **coin**, **cancel-coin** | chance, list, get | ❌ krw/coin/cancel-coin 없음 (빗썸 API 미확인). Bithumb만 **chance** 있음 |
| **service** | status, **api-keys** | status, wallet-status(deprecated) | ❌ api-keys 없음 (빗썸 API 미확인) |
| **stream** | ticker, orderbook, trade, candle, my-order, my-asset | ticker, orderbook, trade, candle, my-order, my-asset | ✅ |
| **agent** | export-schema, help, mcp-serve | export-schema, help, mcp-serve | ✅ |
| **configure** | configure (저장 경로 ~/.upbit/config.json) | configure (~/.bithumb/config.json) | ✅ (경로만 플랫폼별 차이) |

---

## 2. 전역 옵션·동작

| 항목 | Upbit | Bithumb | 동일 여부 |
|------|--------|---------|-----------|
| --output / -o | json, rich | json, rich | ✅ |
| --verbose / -v | 있음 | 있음 | ✅ |
| --ai-help | 있음 | 있음 | ✅ |
| invoke_without_command | False | True | ⚠️ 다름. Bithumb은 `bithumb --ai-help`만으로 JSON 출력 가능. Upbit은 서브커맨드 필요할 수 있음 |
| stdout 규약 | {"success": true, "data": ...} | 동일 | ✅ |
| stderr 에러 규약 | success, error_code, message, suggested_action 등 | 동일 | ✅ |

---

## 3. API/플랫폼 제약으로 인한 차이 (동일 구현 불가)

다음은 빗썸 v2.1.5 문서에 해당 API가 없거나 미확인이라 **의도적으로 구현하지 않은** 항목입니다.

- **market get-orderbook-instruments**: 호가 단위/계층 정보 API 미확인
- **order cancel-all**: 전체 주문 일괄 취소 API 미확인
- **deposit generate-address**: 입금 주소 생성 API 미확인
- **withdraw krw / coin / cancel-coin**: 원화·코인 출금 실행/취소 API 미확인
- **service api-keys**: API 키 목록 조회 API 미확인

위 API가 빗썸 문서에 확인되면 추가 구현 시 동일한 커맨드명·옵션 규약으로 맞출 수 있습니다.

---

## 4. 요약: “완전히 같은가?”

- **구조·규약**: 타이퍼 이름(market, account, order, deposit, withdraw, service, stream, agent, configure), 전역 옵션(--output, --verbose, --ai-help), stdout/stderr JSON 규약, stream/agent 서브커맨드 구성은 **Upbit과 동일**합니다.
- **누락된 커맨드**: get-orderbook-instruments, cancel-all, generate-address, withdraw krw/coin/cancel-coin, service api-keys는 **빗썸 API 미지원(또는 미확인)** 으로 인해 없으며, 이는 “완전 동일”을 막는 유일한 차이입니다.
- **추가된 커맨드**: Bithumb만 **withdraw chance**가 있습니다(Upbit에는 동일 이름 서브커맨드 없음). 기능적으로는 “출금 가능 정보 조회”로 Upbit의 다른 경로와 대응될 수 있음.
- **기타**: service는 **status**로 통일했고, wallet-status는 deprecated alias. deposit/withdraw 서브커맨드 **순서**만 Upbit과 다를 수 있으나, 모든 이름과 옵션 규약은 Upbit과 맞춰 두었습니다.

**결론**: API가 제공되는 범위 안에서는 Upbit과 최대한 동일하게 맞춰 두었고, “완전히 같은지”에 대해서는 **빗썸에 위 5종 API가 없다면 구조·규약·사용법은 동일하고, 해당 5개 커맨드만 플랫폼 차이로 없음**이라고 보면 됩니다.
