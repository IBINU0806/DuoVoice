package app.onevoice.work;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.*;
import android.net.ConnectivityManager;
import android.net.NetworkCapabilities;
import android.os.*;
import android.speech.*;
import android.speech.tts.*;
import android.webkit.*;
import android.view.*;
import android.widget.FrameLayout;
import com.google.android.gms.common.GoogleApiAvailability;
import com.google.android.gms.nearby.Nearby;
import com.google.android.gms.nearby.connection.*;
import com.google.mlkit.common.model.DownloadConditions;
import com.google.mlkit.common.model.RemoteModelManager;
import com.google.mlkit.nl.translate.*;
import org.json.*;
import java.util.*;
import static java.nio.charset.StandardCharsets.UTF_8;

public final class MainActivity extends Activity {
    private static final String SERVICE = "app.onevoice.work";
    private final Set<String> verified = new HashSet<>(), pending = new HashSet<>(), approved = new HashSet<>();
    private ConnectionsClient radio;
    private WebView page;
    private TextToSpeech voice;
    private SpeechRecognizer mic;
    private final LocalSpeech localSpeech=new LocalSpeech();
    private String liveSpeechId="";
    private volatile boolean ready, voiceInitialized;
    private boolean active, busy;
    private int generation, limit;
    private volatile int audioTicket;
    private boolean testing,background;
    private final Handler main=new Handler(Looper.getMainLooper());
    private int translating;
    private String recordingId="";
    private boolean removing,speaking;
    private final AudioDeviceCallback audioRoute=new AudioDeviceCallback(){
        private boolean initialized;
        @Override public void onAudioDevicesAdded(AudioDeviceInfo[] devices){
            if(initialized)interruptAudio();
            initialized=true;
        }
        @Override public void onAudioDevicesRemoved(AudioDeviceInfo[] devices){interruptAudio();}
    };
    private void interruptAudio(){
        if(busy||testing||speaking||voice.isSpeaking()){
            stopMic();voice.stop();speaking=false;event("interrupted","","");
        }
    }
    private String requestedName, commandAfterPermission, requesting;
    // Keep the two most recently used directions warm while the room is active.
    private final LinkedHashMap<String,Translator> engines=new LinkedHashMap<>(4,0.75f,true);
    private boolean releaseEngines;
    private void trimEngines(boolean all){
        releaseEngines|=all;
        if(translating!=0)return;
        int keep=releaseEngines?0:2;
        while(engines.size()>keep){
            String oldest=engines.keySet().iterator().next();
            engines.remove(oldest).close();
        }
        releaseEngines=false;
    }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        FrameLayout safe = new FrameLayout(this);
        safe.setBackgroundColor(0xff10324a);
        safe.setOnApplyWindowInsetsListener((v,w) -> {
            v.setPadding(w.getSystemWindowInsetLeft(),w.getSystemWindowInsetTop(),
                         w.getSystemWindowInsetRight(),w.getSystemWindowInsetBottom());
            return w;
        });
        setContentView(safe);
        try{
            if(WebView.getCurrentWebViewPackage()!=null)page=new WebView(this);
        }catch(android.util.AndroidRuntimeException missingProvider){
            // Some older Android builds list WebView as installed without a usable provider.
        }
        if(page==null){showBook(safe);return;}
        safe.addView(page);
        radio = Nearby.getConnectionsClient(this);
        page.getSettings().setJavaScriptEnabled(true);
        page.getSettings().setCacheMode(WebSettings.LOAD_NO_CACHE);
        page.getSettings().setSaveFormData(false);
        page.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        page.getSettings().setAllowContentAccess(false);
        page.getSettings().setAllowFileAccess(false);
        page.getSettings().setBlockNetworkLoads(true);
        page.setWebViewClient(new WebViewClient(){
            @Override public void onPageFinished(WebView view,String url){
                if(view!=page||isDestroyed())return;
                view.evaluateJavascript("typeof ov==='function' && !!document.getElementById('lang').value",ok->{
                    if(!"true".equals(ok)&&view==page&&!isDestroyed()){
                        safe.removeView(view);
                        page=null;
                        view.destroy();
                        showBook(safe);
                    }
                });
            }
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return true;}
        });
        page.addJavascriptInterface(new Object(){
            @JavascriptInterface public void post(String s) {
                if(s.length()<8192) runOnUiThread(()->handle(s));
            }
        },"OneVoice");
        voice = new TextToSpeech(this,status->{ready=status==TextToSpeech.SUCCESS;voiceInitialized=true;});
        voice.setOnUtteranceProgressListener(new UtteranceProgressListener(){
            private void notifyState(String id,boolean started,boolean failed){
                runOnUiThread(()->{
                    if(isDestroyed())return;
                    boolean live=id.startsWith("speech-");
                    if(live&&!id.equals(liveSpeechId))return;
                    speaking=started;
                    if(live&&!started)liveSpeechId="";
                    if(failed)event("error",live?id:"","voice");
                    else event(started?"speaking":"spoken",live?id:"","");
                });
            }
            @Override public void onStart(String id){notifyState(id,true,false);}
            @Override public void onDone(String id){notifyState(id,false,false);}
            @Override public void onStop(String id,boolean interrupted){notifyState(id,false,false);}
            @Override public void onError(String id){notifyState(id,false,true);}
        });
        getSystemService(AudioManager.class).registerAudioDeviceCallback(audioRoute,main);
        page.loadUrl("file:///android_asset/index.html");
    }
    private void showBook(FrameLayout safe){
        try{
            safe.addView(new Phrasebook(this));
        }catch(java.io.IOException|JSONException ex){
            android.widget.TextView error=new android.widget.TextView(this);
            error.setText("OneVoice · Please reinstall the app.");
            error.setTextColor(0xffffffff);
            safe.addView(error);
        }
    }
    private void event(String type,String id,String value){
        if(isDestroyed()||page==null) return;
        page.evaluateJavascript("window.ov&&ov("+JSONObject.quote(type)+","+JSONObject.quote(id)+","+JSONObject.quote(value)+")",null);
    }
    private void error(String key){event("error","",key);}
    private void closeRoom(){
        generation++;
        active=false;
        requestedName=null;
        requesting=null;
        pending.clear(); verified.clear(); approved.clear();
        if (nearbyAvailable()) {
            radio.stopAdvertising();radio.stopDiscovery();radio.stopAllEndpoints();
        }
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }
    private boolean nearbyAvailable(){
        return GoogleApiAvailability.getInstance().isGooglePlayServicesAvailable(this)==0;
    }
    private boolean authorize(String raw,boolean speech){
        int api=Build.VERSION.SDK_INT;
        List<String> need=new ArrayList<>();
        if(speech)need.add("RECORD_AUDIO");
        else{
            if(api>=31)Collections.addAll(need,"BLUETOOTH_SCAN","BLUETOOTH_CONNECT","BLUETOOTH_ADVERTISE");
            if(api<=32)Collections.addAll(need,"ACCESS_FINE_LOCATION","ACCESS_COARSE_LOCATION");
            if(api>=33)need.add("NEARBY_WIFI_DEVICES");
        }
        need.replaceAll(x->"android.permission."+x);
        need.removeIf(x->checkSelfPermission(x)==PackageManager.PERMISSION_GRANTED);
        if(need.isEmpty())return true;
        if(commandAfterPermission==null){
            commandAfterPermission=raw;
            requestPermissions(need.toArray(new String[0]),10);
        }
        return false;
    }
    @Override public void onRequestPermissionsResult(int code,String[] p,int[] result){
        String raw=commandAfterPermission;commandAfterPermission=null;
        if(code!=10||raw==null)return;
        for(int x:result)if(x!=PackageManager.PERMISSION_GRANTED){error("permission");return;}
        if(result.length==0)error("permission");else handle(raw);
    }
    private void start(String name){
        closeRoom(); active=true;requestedName=name;
        int epoch=generation;
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if(name.isEmpty()){
            radio.startDiscovery(SERVICE,new EndpointDiscoveryCallback(){
                public void onEndpointFound(String id,DiscoveredEndpointInfo info){
                    if(epoch==generation)event("found",id,info.getEndpointName());
                }
                public void onEndpointLost(String id){if(epoch==generation)event("lost",id,"");}
            },new DiscoveryOptions.Builder().setStrategy(Strategy.P2P_STAR).build())
              .addOnFailureListener(e->failedStart(epoch));
        }else{
            limit=name.startsWith("OV1-P-")?1:30;
            radio.startAdvertising(name,SERVICE,callbacks(epoch),
                new AdvertisingOptions.Builder().setStrategy(Strategy.P2P_STAR).build())
                .addOnFailureListener(e->failedStart(epoch));
        }
    }
    private void failedStart(int epoch){
        if(epoch==generation){closeRoom();error("radio");}
    }
    private ConnectionLifecycleCallback callbacks(int epoch){
        return new ConnectionLifecycleCallback(){
            public void onConnectionInitiated(String id,ConnectionInfo info){
                if(epoch!=generation)return;
                if(requestedName.isEmpty()? !id.equals(requesting):
                    (verified.size()+pending.size()>=limit||!"OV1".equals(info.getEndpointName()))){
                    radio.rejectConnection(id);return;
                }
                String digits=info.getAuthenticationDigits();
                if(digits==null||digits.isEmpty()){radio.rejectConnection(id);return;}
                pending.add(id);event("verify",id,digits);
            }
            public void onConnectionResult(String id,ConnectionResolution result){
                if(epoch!=generation)return;
                if(!result.getStatus().isSuccess()){drop(id);return;}
                if(!pending.remove(id)||!approved.remove(id)){radio.disconnectFromEndpoint(id);drop(id);return;}
                verified.add(id);
                if(requestedName.isEmpty())radio.stopDiscovery();
                event("connected",id,"");
            }
            public void onDisconnected(String id){if(epoch==generation)drop(id);}
        };
    }
    private void drop(String id){
        verified.remove(id);pending.remove(id);approved.remove(id);
        if(id.equals(requesting))requesting=null;
        event("gone",id,"");
    }
    private final PayloadCallback payloads=new PayloadCallback(){
        public void onPayloadReceived(String id,Payload p){
            if(!verified.contains(id)||p.getType()!=Payload.Type.BYTES)return;
            byte[] raw=p.asBytes();
            if(raw!=null&&raw.length<=4096)event("packet",id,new String(raw,UTF_8));
        }
        public void onPayloadTransferUpdate(String id,PayloadTransferUpdate u){
            if(u.getStatus()==PayloadTransferUpdate.Status.FAILURE&&verified.contains(id))error("send");
        }
    };
    private void handle(String raw){
        if(isDestroyed()||background)return;
        try{
            JSONObject m=new JSONObject(raw);
            String id=m.optString("id"),v=m.optString("value");
            int epoch=generation;
            switch(m.getString("op")){
                case "start":
                    if(!nearbyAvailable()){error("playServices");break;}
                    if(authorize(raw,false))start(v);
                    break;
                case "connect":
                    if(!active||!requestedName.isEmpty()||requesting!=null)break;
                    requesting=id;
                    radio.requestConnection("OV1",id,callbacks(epoch)).addOnFailureListener(e->{
                        if(epoch==generation){drop(id);error("radio");}
                    });break;
                case "accept":
                    if(pending.contains(id)&&approved.add(id))radio.acceptConnection(id,payloads).addOnFailureListener(e->{
                        if(epoch==generation)drop(id);
                    });break;
                case "reject":if(pending.remove(id)){radio.rejectConnection(id);drop(id);}break;
                case "send":
                    if(verified.contains(id))radio.sendPayload(id,Payload.fromBytes(v.getBytes(UTF_8)))
                        .addOnFailureListener(e->{if(epoch==generation)error("send");});
                    break;
                case "stop":commandAfterPermission=null;localSpeech.unload();closeRoom();stopMic();voice.stop();trimEngines(true);break;
                case "speak":
                    liveSpeechId=m.optString("turn");
                    if(!ready||busy||testing){event("error",liveSpeechId,"voice");break;}
                    Locale locale=Locale.forLanguageTag(id);
                    if(!offlineVoice(locale)){
                        event("error",liveSpeechId,"voice");break;
                    }
                    voice.setSpeechRate("slow".equals(m.optString("rate"))?0.72f:1f);
                    if(voice.speak(v,TextToSpeech.QUEUE_FLUSH,null,liveSpeechId.isEmpty()?UUID.randomUUID().toString():liveSpeechId)==TextToSpeech.ERROR)event("error",liveSpeechId,"voice");
                    break;
                case "audioStatus":audioStatus(id);break;
                case "quiet":liveSpeechId="";speaking=false;voice.stop();break;
                case "copy":
                    android.content.ClipboardManager clipboard=getSystemService(android.content.ClipboardManager.class);
                    clipboard.setPrimaryClip(android.content.ClipData.newPlainText("OneVoice",v));
                    event("copied",id,"");break;
                case "mic":
                    if(authorize(raw,true))listen(id,v,m.optString("detect"),m.optInt("pause"),"1".equals(m.optString("live")),m.optString("force"));
                    break;
                case "finishMic":
                    if(busy&&recordingId.equals(v)){
                        if(mic!=null)mic.stopListening();else localSpeech.finish();
                    }
                    else if(commandAfterPermission!=null){
                        commandAfterPermission=null;event("cancelled","","");
                    }
                    break;
                case "testMic":if(authorize(raw,true))testMic();break;
                case "cancel":
                    if(!active)getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                    commandAfterPermission=null;stopMic();break;
                case "models":
                    RemoteModelManager.getInstance().getDownloadedModels(TranslateRemoteModel.class)
                        .addOnSuccessListener(models->{
                            List<String> installed=new ArrayList<>();
                            for(TranslateRemoteModel model:models)installed.add(model.getLanguage());
                            event("models",id,String.join(",",installed));
                        }).addOnFailureListener(e->event("models",id,""));
                    break;
                case "removeModel":
                    if(removing||translating!=0||!Arrays.asList("vi","ko","zh").contains(id)){
                        event("removed",id,"failed");break;
                    }
                    removing=true;
                    trimEngines(true);
                    RemoteModelManager.getInstance().deleteDownloadedModel(new TranslateRemoteModel.Builder(id).build())
                        .addOnCompleteListener(task->{
                            removing=false;event("removed",id,task.isSuccessful()?"ok":"failed");
                        });
                    break;
                case "translate":
                    if(removing){event("unavailable",id,"");break;}
                    String src=m.getString("src"),dst=m.getString("dst");
                    String k=src+dst;
                    boolean probe=id.startsWith("pack-");
                    Translator engine=probe?null:engines.get(k);
                    if(engine==null){
                        engine=Translation.getClient(new TranslatorOptions.Builder()
                            .setSourceLanguage(src).setTargetLanguage(dst).build());
                        if(!probe)engines.put(k,engine);
                    }
                    Translator t=engine;
                    // Use installed models before consulting the network. Download requests
                    // may otherwise remain queued indefinitely with Wi-Fi turned off.
                    translating++;
                    t.translate(v).continueWithTask(first->{
                            if(first.isSuccessful()||isDestroyed()||!probe)return first;
                            if(getFilesDir().getUsableSpace()<40L*1024*1024){
                                event("storage",id,"");return first;
                            }
                            ConnectivityManager cm=getSystemService(ConnectivityManager.class);
                            NetworkCapabilities net=cm.getNetworkCapabilities(cm.getActiveNetwork());
                            if(net==null||!net.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)
                                    ||!net.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET))return first;
                            return t.downloadModelIfNeeded(new DownloadConditions.Builder().requireWifi().build())
                                .onSuccessTask(n->t.translate(v));
                        })
                        .addOnSuccessListener(result->event("translated",id,result))
                        .addOnFailureListener(e->event("unavailable",id,""))
                        .addOnCompleteListener(task->{translating--;if(probe)t.close();trimEngines(false);});
                    break;
            }
        }catch(Exception e){error("failed");}
    }
    private static boolean usable(Voice candidate){
        return candidate!=null&&!candidate.isNetworkConnectionRequired()
            &&(candidate.getFeatures()==null||
                !candidate.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED));
    }
    private void audioStatus(String id){
        try{
            if(!voiceInitialized){event("audioStatus",id,"");return;}
            Set<String> codes=new TreeSet<>();
            Set<Voice> voices=ready?voice.getVoices():null;
            if(voices!=null)for(Voice v:voices)if(usable(v)){
                String code=v.getLocale().getLanguage();
                if(Arrays.asList("vi","en","ko","zh").contains(code))codes.add(code);
            }
            boolean engine=LocalSpeech.INCLUDED||Build.VERSION.SDK_INT>=31&&SpeechRecognizer.isOnDeviceRecognitionAvailable(this);
            event("audioStatus",id,new JSONObject().put("voices",new JSONArray(codes)).put("engine",engine).toString());
        }catch(Exception unavailable){event("audioStatus",id,"");}
    }
    private boolean offlineVoice(Locale locale){
        int availability=voice.setLanguage(locale);
        Voice current=voice.getVoice();
        if(availability>=0&&usable(current)
                &&current.getLocale().getLanguage().equals(locale.getLanguage()))return true;
        Set<Voice> installed=voice.getVoices();
        if(installed!=null)for(Voice candidate:installed){
            if(usable(candidate)
                &&candidate.getLocale().getLanguage().equals(locale.getLanguage())
                &&voice.setVoice(candidate)==TextToSpeech.SUCCESS)return true;
        }
        return false;
    }
    // Activated only by the explicit five-second test. Keep PCM only in RAM.
    private void testMic(){
        stopMic();voice.stop();
        testing=true;
        int ticket=audioTicket;
        event("micTest","","recording");
        new Thread(()->{
            String status="failed";
            try{status=MicCheck.run(this,()->ticket==audioTicket,()->
                runOnUiThread(()->{if(ticket==audioTicket)event("micTest","","playing");}));}
            catch(Exception ignored){}
            String end=status;
            runOnUiThread(()->{if(ticket==audioTicket){testing=false;event("micTest","",end);}});
        },"OneVoice-MicCheck").start();
    }
    private void listen(String lang,String turn,String other,int pause,boolean live,String force){
        String alternative=force.isEmpty()?other:"";
        if(live)getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        boolean fallback=!live&&LocalSpeech.INCLUDED&&
                (Build.VERSION.SDK_INT<31||!SpeechRecognizer.isOnDeviceRecognitionAvailable(this));
        if((live||fallback)&&LocalSpeech.INCLUDED){
            String a=Locale.forLanguageTag(lang).getLanguage();
            String b=Locale.forLanguageTag(other).getLanguage();
            if(fallback&&b.isEmpty())b=a.equals("en")?"vi":"en";
            List<String> codes=Arrays.asList("vi","en","ko","zh");
            if(!codes.contains(a)||!codes.contains(b)||a.equals(b)){event("error",turn,"liveMissing");return;}
            stopMic();voice.stop();busy=true;recordingId=turn;
            final int current=audioTicket;
            localSpeech.start(getApplicationContext(),a,b,fallback?a:force,
                    ()->runOnUiThread(()->{
                        if(current==audioTicket&&busy)event("processing",turn,"");
                    }),(code,text,error)->runOnUiThread(()->{
                if(isDestroyed()||current!=audioTicket||!busy)return;
                stopMic();
                if(!error.isEmpty()){event("error",turn,error);return;}
                if(!code.isEmpty())event("detected",turn,code);
                event("heard",turn,text);
            }));
            return;
        }
        if(live&&force.isEmpty()&&Build.VERSION.SDK_INT<34){event("error",turn,"liveMissing");return;}
        if(Build.VERSION.SDK_INT<31||!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)){
            error("speech");return;
        }
        stopMic();voice.stop();
        recordingId=turn;mic=SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
        final int ticket=audioTicket;
        mic.setRecognitionListener(new RecognitionListener(){
            public void onResults(Bundle b){
                if(!busy||ticket!=audioTicket)return;
                ArrayList<String> rows=b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                stopMic();
                if(rows!=null&&!rows.isEmpty())event("heard",turn,rows.get(0));else event("error",turn,"unclear");
            }
            public void onError(int n){
                if(busy&&ticket==audioTicket){
                    stopMic();
                    String key=n==SpeechRecognizer.ERROR_RECOGNIZER_BUSY?"busy":
                        n==SpeechRecognizer.ERROR_NO_MATCH||n==SpeechRecognizer.ERROR_SPEECH_TIMEOUT?"unclear":
                        n==SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS?"permission":"speech";
                    event("error",turn,key);
                }
            }
            @Override public void onLanguageDetection(Bundle result){
                if(Build.VERSION.SDK_INT<34||!busy||ticket!=audioTicket||alternative.isEmpty())return;
                int confidence=result.getInt(SpeechRecognizer.LANGUAGE_DETECTION_CONFIDENCE_LEVEL);
                String detected=result.getString(SpeechRecognizer.DETECTED_LANGUAGE,"");
                String code=Locale.forLanguageTag(detected).getLanguage();
                int switched=result.getInt(SpeechRecognizer.LANGUAGE_SWITCH_RESULT,0);
                if(live&&(switched==SpeechRecognizer.LANGUAGE_SWITCH_RESULT_SKIPPED_NO_MODEL||
                        switched==SpeechRecognizer.LANGUAGE_SWITCH_RESULT_FAILED)){
                    event("detected",turn,"");return;
                }
                if(confidence>=SpeechRecognizer.LANGUAGE_DETECTION_CONFIDENCE_LEVEL_CONFIDENT)
                    event("detected",turn,code);
            }
            public void onReadyForSpeech(Bundle b){}
            public void onBeginningOfSpeech(){}
            public void onRmsChanged(float x){}
            public void onBufferReceived(byte[] data){}
            public void onEndOfSpeech(){}
            public void onPartialResults(Bundle b){}
            public void onEvent(int n,Bundle b){}
        });
        busy=true;
        main.postDelayed(()->{
            if(busy&&ticket==audioTicket){stopMic();event("error",turn,"unclear");}
        },15000);
        Intent i=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            .putExtra(RecognizerIntent.EXTRA_LANGUAGE,lang)
            .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true);
        if(Build.VERSION.SDK_INT>=34&&!alternative.isEmpty()){
            if(live){
                i.putExtra(RecognizerIntent.EXTRA_ENABLE_LANGUAGE_SWITCH,RecognizerIntent.LANGUAGE_SWITCH_BALANCED);
                i.putStringArrayListExtra(RecognizerIntent.EXTRA_LANGUAGE_SWITCH_ALLOWED_LANGUAGES,
                    new ArrayList<>(Arrays.asList(lang,alternative)));
            }
            i.putExtra(RecognizerIntent.EXTRA_ENABLE_LANGUAGE_DETECTION,true);
            i.putStringArrayListExtra(RecognizerIntent.EXTRA_LANGUAGE_DETECTION_ALLOWED_LANGUAGES,
                new ArrayList<>(Arrays.asList(lang,alternative)));
        }
        if(pause==350||pause==450||pause==650)
            i.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS,pause);
        mic.startListening(i);
    }
    private void stopMic(){
        audioTicket++;localSpeech.cancel();testing=false;recordingId="";
        busy=false;
        if(mic!=null){mic.cancel();mic.destroy();mic=null;}
    }
    @Override protected void onStart(){super.onStart();background=false;}
    @Override protected void onStop(){
        super.onStop();trimEngines(true);
        if(voice==null)return;
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        localSpeech.unload();
        background=true;
        if(commandAfterPermission!=null){commandAfterPermission=null;error("permission");}
        if(testing){stopMic();event("micTest","","cancel");}
        if(busy){stopMic();event("cancelled","","");}
        voice.stop();event("suspended","","");
        if(active){closeRoom();event("closed","","");}
    }
    @Override protected void onDestroy(){
        main.removeCallbacksAndMessages(null);
        localSpeech.release();
        if(voice==null){super.onDestroy();return;}
        getSystemService(AudioManager.class).unregisterAudioDeviceCallback(audioRoute);
        closeRoom();stopMic();voice.shutdown();
        trimEngines(true);
        if(page!=null)page.destroy();
        super.onDestroy();
    }
}
