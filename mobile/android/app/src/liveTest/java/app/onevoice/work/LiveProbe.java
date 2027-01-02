package app.onevoice.work;

import android.app.Instrumentation;
import android.os.Build;
import android.os.SystemClock;
import java.io.*;
import java.nio.*;
import java.util.*;
import org.json.*;

public final class LiveProbe {
    public static void run(Instrumentation driver,JSONObject report)throws Exception{
        if(!Build.PRODUCT.startsWith("sdk"))throw new IllegalStateException("Emulator only");
        LocalSpeech local=new LocalSpeech();
        JSONArray clips=new JSONArray();
        report.put("clips",clips);
        try{
            JSONArray cases;
            try(InputStream input=driver.getContext().getAssets().open("cases.json")){
                cases=new JSONArray(new Scanner(input,"UTF-8").useDelimiter("\\A").next());
            }
            LocalSpeech.SpeechWindow silence=new LocalSpeech.SpeechWindow();
            for(int n=0;n<350;n++)silence.append(new short[320],320);
            if(silence.finish()!=null)throw new AssertionError("Silence");
            for(String pair:new String[]{"envi","kozh","enko","enzh","kovi","vizh"}){
            String first=pair.substring(0,2),second=pair.substring(2);
            for(int i=0;i<cases.length();i++){
                JSONArray row=cases.getJSONArray(i);
                String id=row.getString(1);
                if(!row.getString(0).equals("quick120")||!(first.equals(row.getString(2))&&second.equals(row.getString(3))||second.equals(row.getString(2))&&first.equals(row.getString(3))))continue;
                byte[] bytes;
                try(DataInputStream in=new DataInputStream(driver.getContext().getAssets().open(id+".wav"))){
                    bytes=new byte[in.available()];in.readFully(bytes);
                }
                ByteBuffer wav=ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN);
                if(wav.getInt(24)!=16000||wav.getShort(22)!=1||wav.getShort(34)!=16)throw new IOException("PCM");
                wav.position(44);
                short[] frame=new short[320];
                LocalSpeech.SpeechWindow window=new LocalSpeech.SpeechWindow();
                while(wav.remaining()>=2){
                    int n=Math.min(frame.length,wav.remaining()/2);
                    for(int j=0;j<n;j++)frame[j]=wav.getShort();
                    if(window.append(frame,n))break;
                }
                float[] samples=window.finish();
                long before=SystemClock.elapsedRealtime();
                String[] result=samples==null?new String[]{"",""}:local.decode(driver.getTargetContext(),samples,first,second);
                clips.put(new JSONArray().put(id).put(row.getString(2)).put(result[0]).put(result[1])
                    .put(SystemClock.elapsedRealtime()-before).put(pair));
            }
            }
            if(clips.length()!=120)throw new AssertionError("Expected 120 pair trials");
        }finally{local.release();}
    }
}
