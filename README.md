# 사진 분류 정리 프로그램

이미지 파일을 OpenAI API로 분석해 카테고리별로 정리하는 로컬 CLI 프로그램입니다.

## 주요 기능

- 입력 폴더에서 이미지 파일을 찾습니다.
- `--recursive` 옵션으로 하위 폴더까지 탐색할 수 있습니다.
- EXIF 촬영일이 있으면 촬영일을 사용하고, 없으면 파일 수정일을 사용합니다.
- OpenAI API로 이미지를 분석해 카테고리와 특성을 추출합니다.
- 카테고리는 `config.json`에서 수정할 수 있습니다.
- 유사도가 낮거나 API 호출에 실패하면 fallback 카테고리를 사용합니다.
- 파일명은 `YYYY-MM-DD-특성.확장자` 형식으로 저장합니다.
- `--output` 옵션으로 결과 폴더를 직접 지정할 수 있습니다.
- `--dry-run` 옵션으로 실제 복사 전에 분류 결과와 저장 예정 경로를 미리 확인할 수 있습니다.
- 처리 결과를 `summary.csv`와 `log.txt`로 저장합니다.

## 설치

```bash
python -m pip install -r requirements.txt
```

## 환경 변수 설정

`.env.example`을 참고해서 프로젝트 루트에 `.env` 파일을 만들고 값을 직접 입력하세요.

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=your_vision_model_here
```

실제 API Key는 코드나 문서에 작성하지 마세요. `.env`는 `.gitignore`에 포함되어 있습니다.

## 카테고리 설정

카테고리는 `config.json`에서 수정합니다.

```json
{
  "categories": ["여행", "음식", "취미", "영수증", "학회"],
  "fallback_category": "기타",
  "fallback_feature": "미분류",
  "confidence_threshold": 0.55
}
```

## 실행

기본 실행:

```bash
python main.py "사진이_있는_폴더_경로"
```

결과 폴더 직접 지정:

```bash
python main.py "사진이_있는_폴더_경로" --output "정리결과_폴더_경로"
```

하위 폴더까지 탐색:

```bash
python main.py "사진이_있는_폴더_경로" --recursive
```

복사 전에 미리 확인:

```bash
python main.py "사진이_있는_폴더_경로" --dry-run
```

`--dry-run` 실행 중에는 각 파일마다 날짜, 분류 결과, 저장 예정 경로가 출력됩니다.

옵션 함께 사용:

```bash
python main.py "사진이_있는_폴더_경로" --output "정리결과_폴더_경로" --recursive --dry-run
```

다른 설정 파일 사용:

```bash
python main.py "사진이_있는_폴더_경로" --config "my_config.json"
```

## 출력 폴더

`--output`을 지정하지 않으면 입력한 사진 폴더 안의 `organized_photos` 폴더에 결과가 생성됩니다.

```text
organized_photos/
  음식/
    2025-04-11-파스타.jpg
  취미/
    2025-07-11-골프.jpg
  여행/
    2020-11-03-시드니.jpg
  기타/
    2025-07-11-미분류.jpg
  summary.csv
  log.txt
```

같은 파일명이 이미 있으면 뒤에 번호가 붙습니다.

```text
2025-07-11-골프.jpg
2025-07-11-골프_002.jpg
```

## 지원 확장자

```text
.jpg, .jpeg, .png, .webp, .bmp, .gif
```

## 테스트 실행

```bash
python -m unittest tests.test_mvp_flow
```

테스트는 실제 OpenAI API를 호출하지 않습니다.

## 폴더 구조

```text
.
├── main.py
├── app_config.py
├── photo_scanner.py
├── date_reader.py
├── image_classifier.py
├── file_organizer.py
├── result_writer.py
├── config.json
├── requirements.txt
├── .env.example
├── docs/
│   ├── requirements.md
│   ├── function-breakdown.md
│   └── mvp-plan.md
└── tests/
    └── test_mvp_flow.py
```
