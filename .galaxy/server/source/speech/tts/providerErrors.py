"""Typed errors shared by TTS provider adapters and the fallback engine."""


class ElevenLabsRequestError(RuntimeError):
    
    """Provider request failure with reservation and diagnostic metadata."""

    def __init__(
        self,
        message : str,
        *,
        rollbackReservation : bool,
        responseDetail : str = "",
    ) -> None:
        
        super().__init__(
            message,
        )
        
        self.rollbackReservation = rollbackReservation
        
        self.responseDetail = responseDetail
