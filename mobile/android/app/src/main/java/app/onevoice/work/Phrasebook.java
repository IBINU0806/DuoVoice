package app.onevoice.work;

import android.app.Activity;
import android.graphics.Typeface;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.View;
import android.view.ViewGroup;
import android.widget.*;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.Locale;

import static java.nio.charset.StandardCharsets.UTF_8;

/** A local, read-only phrase list when the system cannot render the full UI. */
final class Phrasebook extends LinearLayout {
    private static final String[] LANG={"vi","en","ko","zh"};
    private static final String[] NAMES={"Tiếng Việt","English","한국어","简体中文"};
    private static final String[] HELP={
        "Chỉ dùng được sổ câu. Hãy cập nhật hoặc bật Android System WebView rồi mở lại ứng dụng.",
        "Phrasebook only. Enable or update Android System WebView and reopen the app.",
        "문구집만 사용할 수 있습니다. Android System WebView를 사용 설정하거나 업데이트한 후 앱을 다시 여세요.",
        "仅可用短语手册。请启用或更新 Android System WebView 后重新打开应用。"};
    private static final String[] SEARCH={"Tìm trong sổ câu","Search phrases","문구 검색","搜索短语"};
    private static final String[] EMPTY={"Không tìm thấy câu","No matches","검색 결과 없음","未找到短语"};
    private final JSONArray phrases;
    private final ArrayList<JSONObject> rows=new ArrayList<>();
    private final TextView help,empty;
    final EditText query;
    final ListView list;
    private int from=1,to=0;

    Phrasebook(Activity a) throws IOException,JSONException {
        super(a);
        setOrientation(VERTICAL);
        setFocusableInTouchMode(true);
        requestFocus();
        setBackgroundColor(0xffeff4f6);
        setPadding(dp(14),dp(12),dp(14),0);
        StringBuilder raw=new StringBuilder();
        try(BufferedReader in=new BufferedReader(new InputStreamReader(a.getAssets().open("phrases.js"),UTF_8))){
            String line;
            while((line=in.readLine())!=null)raw.append(line).append('\n');
        }
        // Parse the bundled JSON array as data. Never execute JavaScript here.
        phrases=new JSONArray(raw.substring(raw.indexOf("["),raw.lastIndexOf("]")+1));
        String locale=Locale.getDefault().getLanguage();
        for(int i=0;i<LANG.length;i++)if(LANG[i].equals(locale))from=i;
        to=from==0?1:0;
        TextView title=label(21);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setText("OneVoice");
        addView(title);
        help=label(14);
        addView(help);
        LinearLayout line=new LinearLayout(a);
        addView(line);
        Spinner source=selector(a,line,from);
        TextView arrow=label(20);
        arrow.setText(" → ");
        line.addView(arrow);
        Spinner target=selector(a,line,to);
        query=new EditText(a);
        query.setSingleLine(true);
        query.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        query.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_DONE|
                            android.view.inputmethod.EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);
        query.setHintTextColor(0xff506778);
        query.setTextColor(0xff10324a);
        query.setSaveEnabled(false);
        query.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        query.setMinHeight(dp(48));
        addView(query);
        empty=label(16);
        addView(empty);
        list=new ListView(a);
        addView(list,new LayoutParams(LayoutParams.MATCH_PARENT,0,1));
        list.setEmptyView(empty);
        list.setAdapter(new BaseAdapter(){
            public int getCount(){return rows.size();}
            public Object getItem(int index){return rows.get(index);}
            public long getItemId(int index){return index;}
            public View getView(int index,View recycled,ViewGroup parent){
                LinearLayout cell=(LinearLayout)recycled;
                if(cell==null){
                    cell=new LinearLayout(a);
                    cell.setOrientation(VERTICAL);
                    cell.setPadding(dp(4),dp(12),dp(4),dp(12));
                    cell.addView(label(16));
                    TextView translation=label(20);
                    translation.setTypeface(Typeface.DEFAULT_BOLD);
                    translation.setTextColor(0xff005747);
                    cell.addView(translation);
                }
                JSONObject row=rows.get(index);
                for(int i=0;i<2;i++){
                    String code=LANG[i==0?from:to];
                    TextView text=(TextView)cell.getChildAt(i);
                    text.setTextLocale(Locale.forLanguageTag(code));
                    text.setText(row.optString(code));
                }
                return cell;
            }
        });
        AdapterView.OnItemSelectedListener change=new AdapterView.OnItemSelectedListener(){
            public void onNothingSelected(AdapterView<?> parent){}
            public void onItemSelected(AdapterView<?> parent,View view,int index,long id){
                if(parent==source){
                    if(from==index)return;
                    if(index==to){to=from;target.setSelection(to);}
                    from=index;
                    query.setText("");
                }else{
                    if(to==index)return;
                    if(index==from){from=to;source.setSelection(from);query.setText("");}
                    to=index;
                }
                refresh();
            }
        };
        source.setOnItemSelectedListener(change);
        target.setOnItemSelectedListener(change);
        query.addTextChangedListener(new TextWatcher(){
            public void onTextChanged(CharSequence s,int start,int before,int count){}
            public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            public void afterTextChanged(Editable value){refresh();}
        });
        refresh();
    }
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private TextView label(int size){
        TextView v=new TextView(getContext());
        v.setTextSize(size);
        v.setTextColor(0xff10324a);
        return v;
    }
    private Spinner selector(Activity a,LinearLayout line,int current){
        Spinner v=new Spinner(a);
        ArrayAdapter<String> adapter=new ArrayAdapter<>(a,android.R.layout.simple_spinner_item,NAMES);
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        v.setAdapter(adapter);
        v.setSelection(current);
        line.addView(v,new LayoutParams(0,dp(52),1));
        return v;
    }
    private String fold(String s){
        s=s.toLowerCase(Locale.ROOT).trim().replaceAll("\\s+"," ");
        if(from==0)return Normalizer.normalize(s,Normalizer.Form.NFD).replaceAll("\\p{M}","").replace('đ','d');
        return Normalizer.normalize(s,Normalizer.Form.NFC);
    }
    private void refresh(){
        help.setText(HELP[from]);
        query.setHint(SEARCH[from]);
        empty.setText(EMPTY[from]);
        String key=fold(query.getText().toString());
        rows.clear();
        for(int i=0;i<phrases.length();i++){
            JSONObject row=phrases.optJSONObject(i);
            if(row!=null&&fold(row.optString(LANG[from])).contains(key))rows.add(row);
        }
        ((BaseAdapter)list.getAdapter()).notifyDataSetChanged();
        list.setSelection(0);
    }
}
