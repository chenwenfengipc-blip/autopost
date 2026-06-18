"""Video processor — add background music via moviepy."""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def process_video(
    input_path: Path,
    output_dir: Path,
    audio_track_path: str | None = None,
    audio_volume_ratio: float = 0.3,
) -> Path:
    """Add background music to a video, mixing with original audio.

    Args:
        input_path: Path to the original video file.
        output_dir: Directory to write the processed video.
        audio_track_path: Path to an audio file to use as background.
            If None, no audio is added (video passes through).
        audio_volume_ratio: Volume of background music relative to original
            (0.3 = 30% background, 70% original).

    Returns the path to the processed output file.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"processed_{input_path.stem}.mp4"

    if audio_track_path is None or not Path(audio_track_path).exists():
        # No audio to add — just copy/convert
        logger.info("No background audio track; skipping audio mix for %s", input_path)
        _passthrough(input_path, output_path)
        return output_path

    try:
        from moviepy import VideoFileClip, AudioFileClip, CompositeAudioClip

        video = VideoFileClip(str(input_path))
        bg_audio = AudioFileClip(str(audio_track_path))

        # Loop background audio if shorter than video
        if bg_audio.duration < video.duration:
            loops = int(video.duration / bg_audio.duration) + 1
            bg_audio = bg_audio.loop(n=loops)

        # Trim to video length
        bg_audio = bg_audio.subclipped(0, video.duration)

        # Set volumes
        bg_audio = bg_audio.with_volume_scaled(audio_volume_ratio)

        if video.audio is not None:
            original_audio = video.audio.with_volume_scaled(1.0 - audio_volume_ratio)
            final_audio = CompositeAudioClip([original_audio, bg_audio])
        else:
            final_audio = bg_audio

        video = video.with_audio(final_audio)
        video.write_videofile(
            str(output_path),
            codec="libx264",
            audio_codec="aac",
            logger=None,  # suppress moviepy logs
        )
        video.close()
        bg_audio.close()

    except Exception as e:
        logger.exception("Video processing failed for %s, passing through original", input_path)
        _passthrough(input_path, output_path)

    logger.info("Processed video: %s", output_path)
    return output_path


def _passthrough(input_path: Path, output_path: Path):
    """Copy/convert video without audio mixing (fallback)."""
    try:
        from moviepy import VideoFileClip
        video = VideoFileClip(str(input_path))
        video.write_videofile(
            str(output_path),
            codec="libx264",
            audio_codec="aac",
            logger=None,
        )
        video.close()
    except Exception:
        import shutil
        shutil.copy2(input_path, output_path)
