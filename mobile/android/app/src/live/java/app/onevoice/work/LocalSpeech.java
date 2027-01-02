package app.onevoice.work;

import android.content.Context;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import com.k2fsa.sherpa.onnx.*;
import java.util.Arrays;
import java.io.*;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;

/** Single worker owns both the audio input and the native decoder. All samples stay in RAM. */
final class LocalSpeech {
    static final boolean INCLUDED=true;
    interface Callback {void result(String code,String text,String error);}
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private final AtomicInteger epoch=new AtomicInteger();
    private volatile int finishTicket=-1;
    private OfflineRecognizer recognizer;
    private static final int RATE=16000, FRAME=320;
    private String loaded="";
    private static File unpack(Context context,String name,String pair) throws IOException {
        File dir=context.getCacheDir();
        File file=new File(dir,"whisper15-"+pair+name);
        if(file.exists())return file;
        File part=File.createTempFile("loading-", ".part",dir);
        try(InputStream in=context.getAssets().open("speech/"+name);
            FileOutputStream out=new FileOutputStream(part)){
            int remaining=in.available()-(pair.isEmpty()?0:4096);
            byte[] chunk=new byte[65536];
            while(remaining>0){
                int n=in.read(chunk,0,Math.min(chunk.length,remaining));
                if(n<1)throw new EOFException();
                out.write(chunk,0,n);remaining-=n;
            }
            if(!pair.isEmpty()){
                try(InputStream meta=context.getAssets().open("speech/"+pair+".meta")){
                    for(int n;(n=meta.read(chunk))>0;)out.write(chunk,0,n);
                }
            }
        }
        if(!part.renameTo(file))throw new IOException("Speech cache");
        return file;
    }
    private void prepare(Context context,String pair,String force) throws IOException {
        if(recognizer!=null&&loaded.equals(pair+force))return;
        if(recognizer!=null){recognizer.release();recognizer=null;}
        File encoder=unpack(context,"base-encoder.int8.onnx",pair);
        OfflineWhisperModelConfig whisper=new OfflineWhisperModelConfig();
        whisper.setEncoder(encoder.getAbsolutePath());
        whisper.setDecoder(unpack(context,"base-decoder.int8.onnx","").getAbsolutePath());
        whisper.setLanguage(force);
        whisper.setTask("transcribe");
        OfflineRecognizerConfig config=new OfflineRecognizerConfig();
        config.getModelConfig().setWhisper(whisper);
        config.getModelConfig().setTokens(unpack(context,"base-tokens.txt","").getAbsolutePath());
        config.getModelConfig().setNumThreads(2);
        config.getModelConfig().setModelType("whisper");
        recognizer=new OfflineRecognizer(null,config);
        loaded=pair+force;
    }
    String[] decode(Context context,float[] samples,String first,String second) throws IOException {
        return decode(context,samples,first,second,"");
    }
    private String[] decode(Context context,float[] samples,String first,String second,String force) throws IOException {
        prepare(context,first.compareTo(second)<0?first+second:second+first,force);
        OfflineStream stream=recognizer.createStream();
        try{
            stream.acceptWaveform(samples,RATE);
            recognizer.decode(stream);
            OfflineRecognizerResult result=recognizer.getResult(stream);
            String code=result.getLang().replace("<|","").replace("|>","").trim();
            return new String[]{code,result.getText().trim()};
        }finally{stream.release();}
    }
    void start(Context context,String first,String second,String force,Runnable processing,Callback cb){
        final int ticket=epoch.incrementAndGet();
        worker.execute(()->{
            try{
                if(epoch.get()!=ticket)return;
                float[] samples=capture(ticket);
                if(epoch.get()!=ticket)return;
                if(samples==null){cb.result("","","unclear");return;}
                processing.run();
                String[] answer=decode(context,samples,first,second,force);
                if(epoch.get()!=ticket)return;
                String language=answer[0];
                if(!first.equals(language)&&!second.equals(language))language="";
                cb.result(language,answer[1],answer[1].isEmpty()?"unclear":"");
            }catch(SecurityException denied){cb.result("","","permission");}
            catch(IOException|RuntimeException|LinkageError failure){cb.result("","","speech");}
        });
    }
    @android.annotation.SuppressLint("MissingPermission") // MainActivity checks RECORD_AUDIO for every turn.
    private float[] capture(int ticket){
        int min=AudioRecord.getMinBufferSize(RATE,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT);
        if(min<=0)throw new IllegalStateException("No PCM input");
        AudioRecord recorder=new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION,RATE,
                AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT,Math.max(min,FRAME*16));
        try{
            if(recorder.getState()!=AudioRecord.STATE_INITIALIZED)throw new IllegalStateException("Microphone");
            recorder.startRecording();
            if(recorder.getRecordingState()!=AudioRecord.RECORDSTATE_RECORDING)throw new IllegalStateException("Recording");
            short[] frame=new short[FRAME];
            SpeechWindow window=new SpeechWindow();
            while(epoch.get()==ticket){
                int n=recorder.read(frame,0,FRAME);
                if(n<=0)throw new IllegalStateException("Audio stream");
                if(window.append(frame,n)||finishTicket==ticket)return window.finish();
            }
            return null;
        }finally{
            if(recorder.getRecordingState()==AudioRecord.RECORDSTATE_RECORDING)recorder.stop();
            recorder.release();
        }
    }
    // Keep 300 ms before onset, split on a pause and cap a single utterance at 12 seconds.
    static final class SpeechWindow {
        private final float[] data=new float[RATE*20+FRAME];
        private int size,onset=-1,last,active,streak;
        private double floor=80;
        boolean append(short[] frame,int n){
            double power=0;
            for(int i=0;i<n;i++){
                power+=(double)frame[i]*frame[i];
                data[size++]=frame[i]/32768f;
            }
            double rms=Math.sqrt(power/n);
            boolean voiced=rms>Math.max(180,2.8*floor);
            if(onset<0){
                if(!voiced)floor=.94*floor+.06*rms;
                streak=voiced?streak+n:0;
                if(streak>=RATE/12){onset=Math.max(0,size-streak-4800);active=streak;last=size;}
                return onset<0&&size>=RATE*7;
            }
            if(voiced){active+=n;last=size;}
            return size-last>=RATE*4/5||size-onset>=RATE*12;
        }
        float[] finish(){
            return onset<0||active<RATE/5?null:Arrays.copyOfRange(data,onset,Math.min(size,last+3200));
        }
    }
    void finish(){finishTicket=epoch.get();}
    void cancel(){epoch.incrementAndGet();}
    void unload(){
        cancel();
        worker.execute(()->{if(recognizer!=null){recognizer.release();recognizer=null;}});
    }
    void release(){
        unload();worker.shutdown();
    }
}
