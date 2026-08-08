from app.models.image import VisualBrief


def build_openrouter_prompt(
        brief: VisualBrief,
        *,
        scene_title: str,
        tutorial_title: str,
        channel_name: str,
        style: str,
) -> str:

    parts = [
        (
            f"Professional YouTube content illustration "
            f"for channel {channel_name}."
        ),
        f"Style: {style.replace('_', ' ')}.",
        f"Video: {tutorial_title}.",
        f"Scene: {scene_title}.",
    ]

    if brief.optimized_prompt:
        parts.append(brief.optimized_prompt)
    else:
        parts.append(brief.headline)

    if brief.subheadline:
        parts.append(brief.subheadline)

    if brief.bullets:
        parts.append(
            "Include these on-screen points: "
            + "; ".join(brief.bullets[:5])
        )

    if brief.emphasis:
        parts.append(f"Emphasize: {brief.emphasis}")

    parts.append(
        "Clean composition, readable text, modern creator aesthetic, "
        "16:9 landscape, no watermark."
    )

    return " ".join(part.strip() for part in parts if part.strip())
