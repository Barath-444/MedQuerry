"""
MedQuery RAG Chunking Module

Partitioning long medical documents into semantic slices with overlaps.
"""
import tiktoken

class Chunker:
    """
    Implements token-aware splitting rules to split medical texts.
    """

    @staticmethod
    def split_text(text, chunk_size=800, chunk_overlap=150):
        """
        Splits raw text strings into overlapping dictionary chunks based on tokens.
        
        Args:
            text (str): Raw string content.
            chunk_size (int): Max token length of single chunk.
            chunk_overlap (int): Overlap token length between sequential chunks.
            
        Returns:
            list: List of dicts representing segment entries.
        """
        if not text or not text.strip():
            return []

        encoder = tiktoken.get_encoding("cl100k_base")
        tokens = encoder.encode(text)
        token_len = len(tokens)
        chunks = []
        start_idx = 0

        while start_idx < token_len:
            end_idx = min(start_idx + chunk_size, token_len)
            
            segment_tokens = tokens[start_idx:end_idx]
            segment_text = encoder.decode(segment_tokens).strip()
            
            if segment_text:
                chunks.append({
                    'text': segment_text,
                    'page': 1
                })

            if start_pos >= text_len or (end_pos - start_pos) <= 0:
                break

        return chunks
