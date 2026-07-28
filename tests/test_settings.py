from andrea_ai_studio.core.settings import get_app_paths
def test_app_directories_are_created():
    p=get_app_paths(); assert p.data_dir.exists(); assert p.projects_dir.exists(); assert p.exports_dir.exists(); assert p.cache_dir.exists()
