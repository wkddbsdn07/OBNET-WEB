# 쇼츠 영문 카피 초안

기본 실행은 SLASH 템플릿으로 대본, 자막, YouTube 문구를 생성한다. 공개된 실제 상품에 대해 소유자가 아래 옵션을 직접 지정할 때만 유료 초안을 요청한다. `PRODUCT_CODE`는 해당 상품 코드로 바꾼다.

```sh
python3 scripts/generate_short_script.py --code PRODUCT_CODE --copy-provider openai
```

기존 카탈로그 조회에는 `OBNOTE_SUPABASE_PUBLIC_KEY`, 모델 호출에는 전용 환경 변수 `SLASH_OPENAI_API_KEY`가 필요하다. 키 값은 명령행, 문서, 저장소에 넣지 않는다.

공식 Responses API에 상품명(110자), 태그라인(220자), 설명(1,300자), 특징(최대 8개, 각 180자)만 보낸다. 길이 초과나 명백한 URL·토큰이 있으면 요청 전에 중단한다. GPT-4o mini를 도구 없이 호출하며 저장 옵션은 끄고 출력 한도는 600토큰으로 설정한다. 요청은 한 번이며 시간 초과 후에도 과금될 수 있다. 다시 실행하면 별도 요청이 발생한다.

결과는 `dist/obnote-PRODUCT_CODE-openai-review.json`에 저장된다. 출력 폴더는 `--outdir`로 지정할 수 있다. 영문 내레이션 네 줄과 YouTube 제목·소개가 모델 초안이다. 마지막 상품 코드 안내, 카탈로그 링크, 판매자 확인 및 제휴 고지는 기존 템플릿에서 붙인다.

`requires_human_review: true`는 **검토 대기**를 뜻한다. 소유자는 제작 전에 각 문장을 카탈로그와 대조하고 코드·링크·고지를 확인한다. 이 명령은 검토 파일만 만들며 음성 합성, 렌더링, 업로드를 실행하지 않는다.

GitHub Actions에서는 **Render SLASH Shorts template → Run workflow**에서 `main` 브랜치와 공개된 실제 상품 코드를 지정하고 `generate_openai_draft`를 직접 선택한다. 기본값은 `false`다. 전용 Actions secret `SLASH_OPENAI_API_KEY`는 선택한 생성 단계에서만 전달된다. 푸시, 상품 등록, 재사용 워크플로 및 CI는 유료 초안을 요청하지 않는다.

수동 실행 시 검토 파일은 러너 임시 폴더에 기록되며, 검토용 문구는 해당 실행의 요약에서 확인할 수 있다. 저장소가 공개이므로 실행 요약을 비공개 보관소로 사용하지 않는다. 미리보기 아티팩트에는 기존 파일명으로 템플릿 결과만 담긴다. 렌더러와 음성 합성기는 API 초안을 읽지 않는다. 상품 링크는 [SLASH GitHub Pages](https://wkddbsdn07.github.io/SLASH-WEB/?code=1001)를 사용한다.
