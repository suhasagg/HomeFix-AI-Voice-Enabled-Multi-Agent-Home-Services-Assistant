"""CLI for text, speech output, and full microphone interaction."""
import argparse
import uuid
from homefix.graph import build_graph, OfflineGraph
from homefix.voice import VoiceRecorder, VoiceSpeaker, VOICE_OPTIONS
from homefix.config import require_key

class HomeFixAssistant:
    def __init__(self,offline=False,voice='nova',speak=False,native_offline=False):
        self.local=offline and not native_offline
        self.graph=OfflineGraph() if self.local else build_graph(live=not offline and not native_offline)
        self.thread_id=str(uuid.uuid4());self.recorder=VoiceRecorder();self.speaker=VoiceSpeaker(voice) if speak else None
    @property
    def config(self): return {'configurable':{'thread_id':self.thread_id},'recursion_limit':25}
    def reset(self):
        self.thread_id=str(uuid.uuid4())
        if self.local: self.graph.reset()
    def ask(self,query,clarify=None,voice_input=False):
        if not query.strip(): return 'Please enter a request.'
        if clarify is None:
            def clarify(prompt):
                print(prompt)
                if self.speaker: self.speaker.speak(prompt)
                return self.recorder.record_and_transcribe()[1] if voice_input else input('You > ')
        if self.local:
            result=self.graph.invoke(query)
            if result.get('interrupt'): result=self.graph.resume(clarify(result['interrupt']))
        else:
            from langgraph.types import Command
            result=self.graph.invoke({'user_query':query},self.config)
            for _ in range(2):
                interrupts=result.get('__interrupt__',())
                if not interrupts: break
                if len(interrupts)!=1: raise RuntimeError('Unexpected multiple clarification requests')
                result=self.graph.invoke(Command(resume=clarify(str(interrupts[0].value))),self.config)
            if result.get('__interrupt__'): raise RuntimeError('Clarification limit reached; reset and retry')
        answer=result.get('final_answer','No answer available.')
        if self.speaker: self.speaker.speak(answer)
        return answer
    def listen_and_ask(self,duration=5):
        _,text=self.recorder.record_and_transcribe(duration)
        return (text,self.ask(text,voice_input=True)) if text else ('','No speech recognized. Please try again.')

def run_loop(assistant,voice=False,duration=5):
    print('HomeFix AI — synthetic demo. Commands: reset | quit')
    while True:
        try:
            query=input('[Enter] to record > ' if voice else 'You > ').strip()
            if query.lower() in ('q','quit','exit'): break
            if query.lower()=='reset': assistant.reset();print('Conversation reset.');continue
            if voice:
                if query: continue
                _,answer=assistant.listen_and_ask(duration)
            else:
                if not query: continue
                answer=assistant.ask(query)
            print('HomeFix:',answer)
        except (EOFError,KeyboardInterrupt): break
        except Exception as exc:
            assistant.reset(); print(f'Request failed ({type(exc).__name__}); check configuration and retry.')

def main():
    parser=argparse.ArgumentParser(description='HomeFix AI voice-enabled assistant')
    parser.add_argument('--offline',action='store_true',help='Dependency-free local engine')
    parser.add_argument('--native-offline',action='store_true',help='Native graph with deterministic specialists')
    parser.add_argument('--voice',action='store_true');parser.add_argument('--voice-out',action='store_true')
    parser.add_argument('--tts-voice',choices=VOICE_OPTIONS,default='nova');parser.add_argument('--duration',type=int,default=5)
    parser.add_argument('--query',help='One-shot text query')
    args=parser.parse_args()
    if not args.offline and not args.native_offline or args.voice or args.voice_out: require_key()
    assistant=HomeFixAssistant(offline=args.offline, native_offline=args.native_offline,voice=args.tts_voice,speak=args.voice or args.voice_out)
    if args.query: print(assistant.ask(args.query))
    else: run_loop(assistant,args.voice,args.duration)

if __name__=='__main__': main()
