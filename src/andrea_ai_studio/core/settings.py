from dataclasses import dataclass
from pathlib import Path
from platformdirs import user_data_dir

@dataclass(frozen=True, slots=True)
class AppPaths:
    data_dir: Path
    projects_dir: Path
    exports_dir: Path
    cache_dir: Path

def get_app_paths():
    data=Path(user_data_dir("AndreaAIStudio","AndreaAIStudio"))
    paths=AppPaths(data,data/"projects",data/"exports",data/"cache")
    for d in (paths.data_dir,paths.projects_dir,paths.exports_dir,paths.cache_dir): d.mkdir(parents=True,exist_ok=True)
    return paths
