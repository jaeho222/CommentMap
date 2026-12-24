import os

# 무료 서버의 메모리 한도 때문에 초소형 모델로 낮췄던 것을, 워커 분리 후 E5로 되돌렸다.
MODEL_NAME = os.getenv("EMBED_MODEL", "intfloat/multilingual-e5-small")

_model = None


def get_model():
    """
    임베딩 모델이 실제로 필요한 시점에만 로딩한다.

    이미 로딩된 모델이 있으면
    같은 모델 객체를 다시 사용한다.
    """

    global _model

    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(MODEL_NAME)

    return _model


def embed_comments(comments):
    """
    댓글을 의미 벡터(embedding)로 변환한다.

    preprocess를 거친 댓글은 analysis_text를 사용하고,
    없는 경우 기존 text를 사용한다.
    """

    if not comments:
        return []

    texts = []

    for comment in comments:
        text = comment.get(
            "analysis_text",
            comment.get("text", "")
        )

        # E5는 문서 앞에 passage: 를 붙여 학습됐다.
        texts.append(f"passage: {text}")

    model = get_model()

    embeddings = model.encode(
        texts,
        batch_size=16,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    return embeddings