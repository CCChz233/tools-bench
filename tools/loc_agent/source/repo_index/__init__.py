__all__ = ['FileRepository', 'Workspace']


def __getattr__(name):
    if name == 'FileRepository':
        from repo_index.repository import FileRepository

        return FileRepository
    if name == 'Workspace':
        from repo_index.workspace import Workspace

        return Workspace
    raise AttributeError(name)
