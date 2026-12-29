package app.onevoice.work;

import android.content.Context;
import android.os.*;
import android.speech.tts.*;
import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.nl.translate.*;
import com.k2fsa.sherpa.onnx.*;
import java.nio.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;
import org.json.*;

public final class SpeechProbe {
    static final class Listener extends UtteranceProgressListener {
        final CountDownLatch done=new CountDownLatch(1);
        boolean ok;
        public void onStart(String id){}
        public void onDone(String id){ok=true;done.countDown();}
        public void onError(String id){done.countDown();}
    }
    static float[] audio(Context test,String id) throws Exception {
        try(InputStream in=test.getAssets().open(id+".wav")){
            byte[] raw=new byte[in.available()];
            new DataInputStream(in).readFully(raw);
            ByteBuffer buf=ByteBuffer.wrap(raw).order(ByteOrder.LITTLE_ENDIAN);
            if(buf.getInt(24)!=16000||buf.getShort(22)!=1||buf.getShort(34)!=16
                    ||buf.getInt(40)!=raw.length-44)throw new IOException("PCM header");
            buf.position(44);
            float[] v=new float[(raw.length-44)/2];
            for(int i=0;i<v.length;i++)v[i]=buf.getShort()/32768f;
            return v;
        }
    }
    public static void run(Context app,Context test,String size,JSONObject report,TextToSpeech voice)
            throws Exception {
        JSONArray data;
        try(InputStream in=test.getAssets().open("cases.json")){
            data=new JSONArray(new Scanner(in,"UTF-8").useDelimiter("\\A").next());
        }
        JSONArray results=new JSONArray();
        report.put("speech",results);
        String prefix=app.getFilesDir().getAbsolutePath()+"/"+size+"-";
        for(String pair:new String[]{"vi-en","en-vi","ko-zh","zh-ko"}){
            String src=pair.substring(0,2),dst=pair.substring(3);
            OfflineWhisperModelConfig whisper=new OfflineWhisperModelConfig();
            whisper.setEncoder(prefix+"encoder.int8.onnx");
            whisper.setDecoder(prefix+"decoder.int8.onnx");
            whisper.setTask("transcribe");whisper.setLanguage(src);
            OfflineRecognizerConfig config=new OfflineRecognizerConfig();
            config.getModelConfig().setWhisper(whisper);
            config.getModelConfig().setTokens(prefix+"tokens.txt");
            config.getModelConfig().setNumThreads(2);
            config.getModelConfig().setModelType("whisper");
            long init=SystemClock.elapsedRealtime();
            OfflineRecognizer rec=new OfflineRecognizer(null,config);
            report.put("load_"+src,SystemClock.elapsedRealtime()-init);
            Translator translator=Translation.getClient(new TranslatorOptions.Builder()
                .setSourceLanguage(src).setTargetLanguage(dst).build());
            try {
                Locale locale=Locale.forLanguageTag(dst.equals("zh")?"zh-CN":dst.equals("en")?"en-US":dst);
                boolean available=voice.setLanguage(locale)>=0;
                for(int i=0;i<data.length();i++){
                    JSONArray c=data.getJSONArray(i);
                    if(!"quick120".equals(c.getString(0))||!src.equals(c.getString(2))
                         ||!dst.equals(c.getString(3)))continue;
                    String id=c.getString(1);
                    float[] wav=audio(test,id);
                    long a=SystemClock.elapsedRealtime();
                    OfflineStream s=rec.createStream();
                    String heard;
                    try{
                        s.acceptWaveform(wav,16000);rec.decode(s);heard=rec.getResult(s).getText().trim();
                    }finally{s.release();}
                    long b=SystemClock.elapsedRealtime();
                    String out=heard.isEmpty()?"":Tasks.await(translator.translate(heard),20,TimeUnit.SECONDS);
                    long d=SystemClock.elapsedRealtime();
                    long bytes=0;
                    if(available&&!out.isEmpty()){
                        Listener l=new Listener();voice.setOnUtteranceProgressListener(l);
                        File file=File.createTempFile("pilot",".wav",app.getCacheDir());
                        try {
                            if(voice.synthesizeToFile(out,new Bundle(),file,id)==TextToSpeech.SUCCESS
                              &&l.done.await(10,TimeUnit.SECONDS)&&l.ok)bytes=file.length();
                        }finally{file.delete();}
                    }
                    JSONObject record=new JSONObject().put("id",id).put("src",src).put("dst",dst)
                      .put("heard",heard).put("translation",out).put("asr_ms",b-a).put("mt_ms",d-b)
                      .put("synth_ms",SystemClock.elapsedRealtime()-d).put("tts_bytes",bytes)
                      .put("pss_kb",Debug.getPss());
                    results.put(record);
                    try(FileOutputStream f=app.openFileOutput("progress-"+size+".json",Context.MODE_PRIVATE)){
                        f.write(report.toString().getBytes("UTF-8"));
                    }
                }
            } finally {rec.release();translator.close();}
        }
    }
}
