"""Speech synthesis and playback; temporary audio is deleted after speaking."""
from pathlib import Path
import tempfile
from homefix.config import get_client, load_config
VOICE_OPTIONS=('alloy','echo','fable','onyx','nova','shimmer')
class VoiceSpeaker:
    def __init__(self,voice='nova',speed=1.0):
        if voice not in VOICE_OPTIONS: raise ValueError('Unsupported TTS voice')
        if not .25 <= speed <= 4: raise ValueError('Speed must be between .25 and 4')
        self.voice=voice;self.speed=speed
    def synthesise(self,text,path):
        with get_client().audio.speech.with_streaming_response.create(model=load_config()['tts'],voice=self.voice,input=text,speed=self.speed,response_format='wav') as response:
            response.stream_to_file(path)
    def play(self,path):
        import soundfile as sf
        import sounddevice as sd
        data,rate=sf.read(path);sd.play(data,rate);sd.wait()
    def speak(self,text):
        with tempfile.TemporaryDirectory(prefix='homefix-') as folder:
            path=Path(folder)/'speech.wav';self.synthesise(text,path);self.play(path)
