package fx;
import android.os.Bundle;
import android.widget.EditText;

public class MainActivity extends Base {
    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        setContentView(R.layout.activity_main);
        findViewById(R.id.btn_save).setOnClickListener(v -> save());
        EditText name = findViewById(R.id.input_name);
        name.addTextChangedListener(watcher);
        add(new TextView(this));
    }

    public void showHelp(View view) {
    }

    void send() {
        request("POST", "/v1/entries", null);
        request("GET", "/v1/version", null);
        request("POST", "/v1/settings", null);
    }
}