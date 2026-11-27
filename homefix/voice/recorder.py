"""Microphone recording and OpenAI speech recognition."""
import io
from homefix.config import get_client, load_config

class VoiceRecorder:
    def __init__(self,sample_rate=16000): self.sample_rate=sample_rate
    def record_audio(self,duration=5):
        if not 1 <= duration <= 30: raise ValueError('Recording duration must be 1–30 seconds')
        import sounddevice as sd
        audio=sd.rec(int(duration*self.sample_rate),samplerate=self.sample_rate,channels=1,dtype='float32')
        sd.wait(); return audio.flatten()
    def transcribe(self,audio):
        import soundfile as sf
        buf=io.BytesIO(); sf.write(buf,audio,self.sample_rate,format='WAV'); buf.seek(0); buf.name='request.wav'
        response=get_client().audio.transcriptions.create(model=load_config()['stt'],file=buf)
        return response.text.strip()
    def record_and_transcribe(self,duration=5):
        audio=self.record_audio(duration); return audio,self.transcribe(audio)
