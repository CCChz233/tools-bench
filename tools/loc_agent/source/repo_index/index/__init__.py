__all__ = ['CodeIndex', 'IndexSettings', 'SimpleFaissVectorStore']


def __getattr__(name):
    if name == 'CodeIndex':
        from repo_index.index.code_index import CodeIndex

        return CodeIndex
    if name == 'IndexSettings':
        from repo_index.index.settings import IndexSettings

        return IndexSettings
    if name == 'SimpleFaissVectorStore':
        from repo_index.index.simple_faiss import SimpleFaissVectorStore

        return SimpleFaissVectorStore
    raise AttributeError(name)
