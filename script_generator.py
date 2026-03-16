"""
Script generator using the Claude API (claude-opus-4-6).
Analyzes Instagram video transcripts + engagement data to generate a new script.
"""

import anthropic


def generate_script(
    analyzed_videos: list,
    user_idea: str,
    client: anthropic.Anthropic,
) -> str:
    """
    Generate a new Instagram video script using Claude.

    Streams the output directly to stdout while also collecting and returning
    the full script as a string.

    Args:
        analyzed_videos: List of dicts, each containing:
            - url, transcript, likes, comments, views, caption
        user_idea: The user's description of what they want the new video to be about.
        client: An initialised anthropic.Anthropic client.

    Returns:
        The generated script as a string.
    """
    # Build per-video context blocks
    video_blocks = []
    for i, video in enumerate(analyzed_videos, 1):
        engagement_parts = []
        if video.get("likes") is not None:
            engagement_parts.append(f"Likes: {video['likes']:,}")
        if video.get("comments") is not None:
            engagement_parts.append(f"Comments: {video['comments']:,}")
        if video.get("views") is not None:
            engagement_parts.append(f"Views: {video['views']:,}")
        engagement_str = " | ".join(engagement_parts) if engagement_parts else "N/A"

        caption = video.get("caption") or ""
        caption_snippet = caption[:400] + ("..." if len(caption) > 400 else "")

        transcript = video.get("transcript") or "Transcript unavailable"

        video_blocks.append(
            f"### Video {i} — {video.get('url', '')}\n"
            f"**Engagement:** {engagement_str}\n"
            f"**Caption:** {caption_snippet or 'N/A'}\n"
            f"**Transcript:**\n{transcript}\n"
        )

    video_analysis = "\n---\n".join(video_blocks)

    system_prompt = (
        "You are an expert Instagram content strategist and scriptwriter. "
        "You deeply understand what makes short-form video content go viral: "
        "pattern-interrupt hooks, pacing, storytelling structure, social proof, "
        "emotional triggers, and clear calls to action.\n\n"
        "When given examples of high-performing videos and a new idea, you:\n"
        "1. Identify the specific hooks, pacing, language patterns, and structural "
        "techniques that drive engagement in those examples.\n"
        "2. Apply those winning patterns to craft a new, original script for the "
        "user's idea — ready to film, word-for-word."
    )

    user_message = (
        f"I've analysed {len(analyzed_videos)} Instagram video(s) from my niche. "
        "Here is the data:\n\n"
        f"{video_analysis}\n"
        "---\n\n"
        f"**My New Video Idea:**\n{user_idea}\n\n"
        "Please do the following:\n\n"
        "## 1. Pattern Analysis (brief)\n"
        "Summarise the key techniques from the example videos: hooks, pacing, "
        "sentence length, emotional beats, CTAs, and any structural patterns.\n\n"
        "## 2. Generated Script\n"
        "Write a complete, word-for-word Instagram script that:\n"
        "- Opens with a scroll-stopping hook (≤ 3 seconds / ~10 words)\n"
        "- Uses the winning patterns identified above\n"
        "- Is fully tailored to my idea\n"
        "- Includes [delivery notes] in square brackets\n"
        "- Has clear section labels (Hook / Problem / Solution / CTA, etc.)\n"
        "- Ends with a compelling CTA\n"
        "- Includes an estimated read-time (e.g. ~45 seconds)\n\n"
        "Format the script so I can hand it directly to a creator to film."
    )

    collected: list[str] = []

    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=4096,
        thinking={"type": "adaptive"},
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
            collected.append(text)

    print()  # trailing newline after streaming
    return "".join(collected)
