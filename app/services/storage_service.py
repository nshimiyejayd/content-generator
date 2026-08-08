import json
from pathlib import Path

from app.config.settings import settings
from app.models.audio import TutorialAudioResult
from app.models.background_music import BackgroundMusicResult
from app.models.image import TutorialImageResult
from app.models.subtitle import TutorialSubtitleResult
from app.models.tutorial import Tutorial
from app.models.video import TutorialVideoResult


class StorageService:

    def __init__(self):
        self.base_path = Path(settings.storage_path)
        self.tutorials_path = self.base_path / "tutorials"
        self.tutorials_path.mkdir(
            parents=True,
            exist_ok=True
        )

    def get_tutorial_dir(
            self,
            tutorial_id: str
    ) -> Path:

        path = self.tutorials_path / tutorial_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_audio_dir(
            self,
            tutorial_id: str
    ) -> Path:

        path = self.get_tutorial_dir(tutorial_id) / "audio"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_images_dir(
            self,
            tutorial_id: str
    ) -> Path:

        path = self.get_tutorial_dir(tutorial_id) / "images"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_scenes_video_dir(
            self,
            tutorial_id: str
    ) -> Path:

        path = self.get_tutorial_dir(tutorial_id) / "scenes"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_final_video_dir(
            self,
            tutorial_id: str
    ) -> Path:

        path = self.get_tutorial_dir(tutorial_id) / "final"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_scene_audio_path(
            self,
            tutorial_id: str,
            scene_number: int
    ) -> Path:

        filename = f"scene-{scene_number:03d}.wav"
        return self.get_audio_dir(tutorial_id) / filename

    def get_scene_image_path(
            self,
            tutorial_id: str,
            scene_number: int
    ) -> Path:

        filename = f"scene-{scene_number:03d}.png"
        return self.get_images_dir(tutorial_id) / filename

    def get_scene_images_dir(
            self,
            tutorial_id: str,
            scene_number: int,
    ) -> Path:

        path = self.get_images_dir(tutorial_id) / f"scene-{scene_number:03d}"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_scene_image_paths(
            self,
            tutorial_id: str,
            scene_number: int,
    ) -> list[Path]:
        """Return all images for a scene (multi-image dir, else primary PNG)."""

        scene_dir = (
            self.get_images_dir(tutorial_id) / f"scene-{scene_number:03d}"
        )
        if scene_dir.is_dir():
            images = sorted(
                [
                    path for path in scene_dir.iterdir()
                    if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
                    and path.is_file()
                ]
            )
            if images:
                return images

        primary = self.get_scene_image_path(tutorial_id, scene_number)
        if primary.exists():
            return [primary]
        return []

    def clear_scene_images(
            self,
            tutorial_id: str,
            scene_number: int,
    ) -> None:
        primary = self.get_scene_image_path(tutorial_id, scene_number)
        primary.unlink(missing_ok=True)

        scene_dir = (
            self.get_images_dir(tutorial_id) / f"scene-{scene_number:03d}"
        )
        if scene_dir.is_dir():
            for child in scene_dir.iterdir():
                if child.is_file():
                    child.unlink(missing_ok=True)

    def get_scene_video_path(
            self,
            tutorial_id: str,
            scene_number: int
    ) -> Path:

        filename = f"scene-{scene_number:03d}.mp4"
        return self.get_scenes_video_dir(tutorial_id) / filename

    def get_final_video_path(
            self,
            tutorial_id: str
    ) -> Path:

        return self.get_final_video_dir(tutorial_id) / "tutorial.mp4"

    def get_subtitles_dir(
            self,
            tutorial_id: str,
    ) -> Path:

        path = self.get_tutorial_dir(tutorial_id) / "subtitles"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_scene_subtitle_path(
            self,
            tutorial_id: str,
            scene_number: int,
    ) -> Path:

        filename = f"scene-{scene_number:03d}.srt"
        return self.get_subtitles_dir(tutorial_id) / filename

    def get_final_subtitle_path(
            self,
            tutorial_id: str,
            language: str = "en",
            extension: str = "srt",
    ) -> Path:

        safe_lang = language.strip().lower() or "en"
        ext = extension.lstrip(".")
        return self.get_subtitles_dir(tutorial_id) / f"tutorial.{safe_lang}.{ext}"

    def get_burned_video_path(
            self,
            final_dir: Path,
    ) -> Path:
        """Burned captions overwrite the final deliverable MP4."""

        return final_dir / "tutorial.mp4"

    def save_subtitle_manifest(
            self,
            result: TutorialSubtitleResult,
    ) -> str:

        subtitles_dir = self.get_subtitles_dir(result.tutorial_id)
        file_path = subtitles_dir / "manifest.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(
                result.model_dump(),
                file,
                indent=2,
                ensure_ascii=False,
            )

        return str(file_path)

    def save_tutorial(
            self,
            tutorial: Tutorial
    ) -> str:

        tutorial_dir = self.get_tutorial_dir(tutorial.id)
        file_path = tutorial_dir / "tutorial.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(
                tutorial.model_dump(),
                file,
                indent=2,
                ensure_ascii=False
            )

        # Remove legacy flat copy if present
        legacy_path = self.tutorials_path / f"{tutorial.id}.json"
        if legacy_path.exists():
            legacy_path.unlink(missing_ok=True)

        return str(file_path)

    def get_tutorial(
            self,
            tutorial_id: str
    ) -> Tutorial | None:

        canonical = self.tutorials_path / tutorial_id / "tutorial.json"
        legacy = self.tutorials_path / f"{tutorial_id}.json"

        if canonical.exists():
            with open(canonical, "r", encoding="utf-8") as file:
                tutorial = Tutorial(**json.load(file))
            if legacy.exists():
                legacy.unlink(missing_ok=True)
            return tutorial

        if legacy.exists():
            with open(legacy, "r", encoding="utf-8") as file:
                tutorial = Tutorial(**json.load(file))
            # Migrate into the folder layout and drop the orphan root file
            self.save_tutorial(tutorial)
            return tutorial

        return None

    def get_background_music_path(
            self,
            tutorial_id: str,
    ) -> Path:
        return self.get_audio_dir(tutorial_id) / "background.wav"

    def save_background_music_manifest(
            self,
            result: BackgroundMusicResult,
    ) -> str:
        audio_dir = self.get_audio_dir(result.tutorial_id)
        file_path = audio_dir / "background-manifest.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(
                result.model_dump(),
                file,
                indent=2,
                ensure_ascii=False,
            )

        return str(file_path)

    def save_audio_manifest(
            self,
            result: TutorialAudioResult
    ) -> str:

        audio_dir = self.get_audio_dir(result.tutorial_id)
        file_path = audio_dir / "manifest.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(
                result.model_dump(),
                file,
                indent=2,
                ensure_ascii=False
            )

        return str(file_path)

    def save_image_manifest(
            self,
            result: TutorialImageResult
    ) -> str:

        images_dir = self.get_images_dir(result.tutorial_id)
        file_path = images_dir / "manifest.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(
                result.model_dump(),
                file,
                indent=2,
                ensure_ascii=False
            )

        return str(file_path)

    def save_video_manifest(
            self,
            result: TutorialVideoResult
    ) -> str:

        final_dir = self.get_final_video_dir(result.tutorial_id)
        file_path = final_dir / "manifest.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(
                result.model_dump(),
                file,
                indent=2,
                ensure_ascii=False
            )

        return str(file_path)
