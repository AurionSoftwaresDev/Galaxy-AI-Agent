"""Shared PCM playback and WAV decoding for speech providers."""

import io
import wave

import numpy

from source.speech.core import speechState


def _audioPlay(
    samples : numpy.ndarray,
    sampleRate : int,
) -> bool:

    try:

        import sounddevice

    except ImportError as error:

        raise RuntimeError(
            "Audio playback needs the existing sounddevice dependency.",
        ) from error

    speechState.playbackStopEvent.clear()

    speechState.setSpeaking(
        True,
    )

    try:

        with sounddevice.OutputStream(
            samplerate = sampleRate,
            channels = 1 if samples.ndim == 1 else samples.shape[1],
            dtype = "float32",
        ) as stream:

            for offset in range(
                0,
                len(
                    samples,
                ),
                1024,
            ):

                if speechState.playbackStopEvent.is_set():

                    break

                frame = samples[offset:offset + 1024]
                monoFrame = frame if frame.ndim == 1 else numpy.mean(frame, axis = 1)
                rms = float(numpy.sqrt(numpy.mean(numpy.square(monoFrame))))
                frequencies = numpy.abs(numpy.fft.rfft(monoFrame))[1:]
                bands = numpy.array_split(frequencies, 32)
                bandLevels = numpy.asarray(
                    [float(numpy.mean(band)) if band.size else 0.0 for band in bands],
                    dtype = numpy.float32,
                )
                peak = float(bandLevels.max()) if bandLevels.size else 0.0
                spectrum = (
                    tuple(float(value / peak) for value in bandLevels)
                    if peak > 0
                    else ()
                )
                speechState.setPlaybackMetrics(
                    min(1.0, rms * 4.0),
                    spectrum,
                )
                stream.write(frame)

        return True

    finally:

        speechState.setSpeaking(
            False,
        )

        speechState.playbackStopEvent.clear()

def _playWavBytes(
    data : bytes,
) -> bool:

    with wave.open(
        io.BytesIO(
            data,
        ),
        "rb",
    ) as source:

        channels = source.getnchannels()

        sampleRate = source.getframerate()

        width = source.getsampwidth()

        raw = source.readframes(
            source.getnframes(),
        )

    if width == 2:

        samples = numpy.frombuffer(
            raw,
            dtype = "<i2",
        ).astype(
            numpy.float32,
        ) / 32768.0

    elif width == 4:

        samples = (numpy.frombuffer(
            raw,
            dtype = "<i4",
        ).astype(
            numpy.float32,
        ) / 2147483648.0)

    else:

        raise RuntimeError(
            f"Unsupported generated audio sample width: {width}",
        )

    samples = samples.reshape(
        (-1, channels),
    ) if channels > 1 else samples

    return _audioPlay(
        samples,
        sampleRate,
    )
