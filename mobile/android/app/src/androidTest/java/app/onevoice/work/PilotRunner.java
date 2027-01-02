package app.onevoice.work;

import android.app.*;
import android.content.*;
import android.os.*;
import android.speech.SpeechRecognizer;
import android.speech.tts.*;
import com.google.android.gms.common.GoogleApiAvailability;
import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.common.model.*;
import com.google.mlkit.nl.translate.*;
import org.json.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;
import static java.nio.charset.StandardCharsets.UTF_8;
import static java.util.concurrent.TimeUnit.SECONDS;

/** Android test APK only. Always target an isolated emulator. */
public final class PilotRunner extends Instrumentation {
    private String phase;
    private final String[] codes={"vi","en","ko","zh"};
    private final JSONObject report=new JSONObject();
    private Context app;
    private TextToSpeech tts;

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        phase=args.getString("phase","offline");
        start();
    }
    @Override public void onStart() {
        app=getTargetContext();
        Bundle result=new Bundle();
        int status=Activity.RESULT_OK;
        try {
            report.put("phase",phase).put("model",Build.MODEL).put("sdk",Build.VERSION.SDK_INT);
            report.put("playServices",GoogleApiAvailability.getInstance().isGooglePlayServicesAvailable(app));
            if(Build.VERSION.SDK_INT>=31)report.put("asr",SpeechRecognizer.isOnDeviceRecognitionAvailable(app));
            probeVoices();
            if("live".equals(phase))Class.forName("app.onevoice.work.LiveProbe")
                .getMethod("run",Instrumentation.class,JSONObject.class).invoke(null,this,report);
            else if("prepare".equals(phase))prepare();
            else if("offline".equals(phase))translate();
            else if("conversation".equals(phase))UiProbe.conversation(this,report);
            else if("smoke".equals(phase))UiProbe.smoke(this,report);
            else if("ui".equals(phase))UiProbe.test(this,report);
            else if("soak".equals(phase))UiProbe.soak(this,report);
            else if("tiny".equals(phase)||"base".equals(phase))
                Class.forName("app.onevoice.work.SpeechProbe").getMethod("run",Context.class,
                    Context.class,String.class,JSONObject.class,TextToSpeech.class)
                    .invoke(null,app,getContext(),phase,report,tts);
            else throw new IllegalArgumentException(phase);
        } catch (Throwable e) {
            status=Activity.RESULT_CANCELED;
            result.putString("exception",android.util.Log.getStackTraceString(e));
        } finally {
            if(tts!=null)tts.shutdown();
            try(FileOutputStream file=app.openFileOutput("g1-"+phase+".json",Context.MODE_PRIVATE)){
                file.write(report.toString().getBytes(UTF_8));
            }catch(Exception e){status=Activity.RESULT_CANCELED;result.putString("file",e.toString());}
            result.putString("phase",phase);
            finish(status,result);
        }
    }
    private void probeVoices() throws Exception {
        CountDownLatch done=new CountDownLatch(1);
        int[] status={-1};
        runOnMainSync(()->tts=new TextToSpeech(app,v->{status[0]=v;done.countDown();}));
        done.await(8,SECONDS);
        JSONObject map=new JSONObject();
        for(String lang:codes){
            int count=0;
            if(status[0]==TextToSpeech.SUCCESS) {
                int code=tts.setLanguage(Locale.forLanguageTag(lang));
                report.put("locale_"+lang,code);
            }
            if(status[0]==TextToSpeech.SUCCESS && tts.getVoices()!=null)
                for(Voice v:tts.getVoices())if(lang.equals(v.getLocale().getLanguage())&&!v.isNetworkConnectionRequired())count++;
            map.put(lang,count);
        }
        report.put("tts",map).put("ttsStatus",status[0]);
    }
    private void prepare() throws Exception {
        if(!Build.FINGERPRINT.contains("generic")&&!Build.PRODUCT.startsWith("sdk_"))
            throw new IllegalStateException("Use a test emulator only");
        RemoteModelManager manager=RemoteModelManager.getInstance();
        DownloadConditions wifi=new DownloadConditions.Builder().requireWifi().build();
        JSONObject packs=new JSONObject();
        report.put("packs",packs);
        for(String lang:codes){
            if("en".equals(lang))continue;
            TranslateRemoteModel m=new TranslateRemoteModel.Builder(lang).build();
            boolean had=Tasks.await(manager.isModelDownloaded(m),20,SECONDS);
            Tasks.await(manager.download(m,wifi),180,SECONDS);
            if(lang.equals("ko")&&!had){
                Tasks.await(manager.deleteDownloadedModel(m),30,SECONDS);
                report.put("removedKo",!Tasks.await(manager.isModelDownloaded(m),20,SECONDS));
                Tasks.await(manager.download(m,wifi),180,SECONDS);
            }
            packs.put(lang,Tasks.await(manager.isModelDownloaded(m),20,SECONDS));
        }
    }
    private void translate() throws Exception {
        JSONArray cases;
        try(InputStream stream=getContext().getAssets().open("cases.json")){
            cases=new JSONArray(new Scanner(stream,"UTF-8").useDelimiter("\\A").next());
        }
        JSONArray results=new JSONArray();
        report.put("results",results);
        for(String src:codes)for(String dst:codes){
            if(src.equals(dst))continue;
            Translator t=Translation.getClient(new TranslatorOptions.Builder().setSourceLanguage(src)
                .setTargetLanguage(dst).build());
            try{
                for(int i=0;i<cases.length();i++){
                    JSONArray row=cases.getJSONArray(i);
                    if(!src.equals(row.getString(2))||!dst.equals(row.getString(3)))continue;
                    String input=row.getString(4);
                    long start=SystemClock.elapsedRealtime();
                    String output="",failure="";
                    if(input.trim().isEmpty())failure="empty ASR";
                    else try{
                        output=Tasks.await(t.translate(input),20,SECONDS);
                    }catch(Exception e){failure=e.toString();}
                    results.put(new JSONArray().put(row.getString(0)).put(row.getString(1)).put(src)
                        .put(dst).put(output).put(SystemClock.elapsedRealtime()-start).put(failure));
                }
            }finally{t.close();}
        }
    }
}
