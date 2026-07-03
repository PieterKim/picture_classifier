# 확장 MVP 설계 문서

## 1. 목표

OpenAI API 기반 사진 분류 프로그램에 실사용 편의 기능을 추가합니다.

## 2. 추가된 기능

- `--output`: 결과 폴더 직접 지정
- `--recursive`: 하위 폴더 탐색
- `summary.csv`, `log.txt`: 처리 결과 저장
- `--dry-run`: 복사 전 분류 결과 미리보기
- `config.json`: 카테고리 설정 파일화

## 3. 실행 예시

```bash
python main.py "사진폴더" --output "정리결과" --recursive
```

```bash
python main.py "사진폴더" --dry-run
```

## 4. 완료 기준

- 결과 폴더를 사용자가 직접 지정할 수 있습니다.
- 하위 폴더 이미지를 탐색할 수 있습니다.
- dry-run에서는 이미지를 복사하지 않습니다.
- dry-run에서도 예정 결과를 `summary.csv`, `log.txt`로 저장합니다.
- 카테고리는 코드 수정 없이 `config.json`에서 바꿀 수 있습니다.
- 테스트는 실제 OpenAI API 호출 없이 통과합니다.
