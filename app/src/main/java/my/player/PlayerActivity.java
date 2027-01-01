package my.player;

import android.app.Activity;
import android.os.Bundle;
import android.view.*;
import android.widget.*;

public class PlayerActivity extends Activity {
  VideoView video;
  String key;
  int position;

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON | WindowManager.LayoutParams.FLAG_FULLSCREEN);
    key = "p" + getIntent().getLongExtra("id", 0);
    position = getSharedPreferences("pos", 0).getInt(key, 0);
    long end = getIntent().getLongExtra("end", 0);
    if (end > 0 && position > end - 3000) position = 0;
    FrameLayout root = new FrameLayout(this);
    root.setBackgroundColor(0xFF000000);
    video = new VideoView(this);
    root.addView(video, new FrameLayout.LayoutParams(-1, -1, Gravity.CENTER));
    setContentView(root);
    MediaController controls = new MediaController(this);
    controls.setAnchorView(video);
    video.setMediaController(controls);
    video.setVideoURI(getIntent().getData());
    video.setOnCompletionListener(m -> finish());
  }

  @Override protected void onResume() {
    super.onResume();
    video.seekTo(position);
    video.start();
  }

  @Override protected void onPause() {
    int now = video.getCurrentPosition();
    if (now > 0) position = now;
    getSharedPreferences("pos", 0).edit().putInt(key, position).apply();
    super.onPause();
  }
}
