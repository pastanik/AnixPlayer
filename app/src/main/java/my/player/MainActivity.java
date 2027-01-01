package my.player;

import android.Manifest;
import android.app.Activity;
import android.content.*;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.*;
import android.provider.MediaStore;
import android.util.Size;
import android.view.*;
import android.widget.*;
import java.util.*;
import java.util.concurrent.*;

public class MainActivity extends Activity {
  static class Video { long id, duration; String name, folder; Uri uri; }
  static final int ACCENT = 0xFFFFB020;
  final List<Video> all = new ArrayList<>();
  final ExecutorService pool = Executors.newFixedThreadPool(3);
  String folder, shown; // folder: null = главный экран, "" = все видео
  ScrollView scroll;

  String permission() {
    return Build.VERSION.SDK_INT >= 33 ? Manifest.permission.READ_MEDIA_VIDEO : Manifest.permission.READ_EXTERNAL_STORAGE;
  }

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    if (checkSelfPermission(permission()) != PackageManager.PERMISSION_GRANTED)
      requestPermissions(new String[]{permission()}, 1);
  }

  @Override protected void onResume() { super.onResume(); load(); show(); }

  @Override public void onRequestPermissionsResult(int c, String[] p, int[] r) { load(); show(); }

  @Override public void onBackPressed() {
    if (folder != null) { folder = null; show(); } else super.onBackPressed();
  }

  void load() {
    all.clear();
    String[] cols = {"_id", "_display_name", "duration", "bucket_display_name"};
    try (Cursor c = getContentResolver().query(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, cols, null, null, "date_added DESC")) {
      while (c != null && c.moveToNext()) {
        Video v = new Video();
        v.id = c.getLong(0);
        v.name = c.getString(1);
        v.duration = c.getLong(2);
        v.folder = c.getString(3) == null ? "Память" : c.getString(3);
        v.uri = ContentUris.withAppendedId(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, v.id);
        all.add(v);
      }
    }
  }

  int dp(int x) { return (int) (x * getResources().getDisplayMetrics().density); }

  TextView text(String s, int size, int color) {
    TextView t = new TextView(this);
    t.setText(s);
    t.setTextSize(size);
    t.setTextColor(color);
    t.setPadding(dp(16), dp(10), dp(16), dp(10));
    return t;
  }

  static String time(long ms) {
    long s = ms / 1000;
    return String.format(Locale.US, "%d:%02d:%02d", s / 3600, s / 60 % 60, s % 60);
  }

  void show() {
    int y = scroll != null && Objects.equals(shown, folder) ? scroll.getScrollY() : 0;
    shown = folder;
    LinearLayout root = new LinearLayout(this);
    root.setOrientation(LinearLayout.VERTICAL);
    root.setFitsSystemWindows(true);
    root.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{0xFF050A1A, 0xFF1D3448, 0xFF050A14}));
    root.addView(text(folder == null ? "Мой плеер" : folder.isEmpty() ? "Все видео" : folder, 24, -1));
    LinearLayout box = new LinearLayout(this);
    box.setOrientation(LinearLayout.VERTICAL);
    scroll = new ScrollView(this);
    scroll.addView(box);
    root.addView(scroll);
    setContentView(root);
    if (folder == null) home(box);
    else for (Video v : all) if (folder.isEmpty() || folder.equals(v.folder)) box.addView(card(v, false));
    scroll.post(() -> scroll.scrollTo(0, y));
  }

  void home(LinearLayout box) {
    TextView every = text("▶  Все видео", 17, ACCENT);
    every.setOnClickListener(x -> { folder = ""; show(); });
    box.addView(every);
    SharedPreferences pr = getSharedPreferences("pos", 0);
    LinearLayout row = new LinearLayout(this);
    for (Video v : all) if (pr.contains("p" + v.id) && row.getChildCount() < 10) row.addView(card(v, true));
    HorizontalScrollView h = new HorizontalScrollView(this);
    h.addView(row);
    box.addView(h);
    Map<String, Integer> folders = new TreeMap<>();
    for (Video v : all) folders.merge(v.folder, 1, Integer::sum);
    box.addView(text("Папки: " + folders.size(), 14, 0xFFAAAAAA));
    for (Map.Entry<String, Integer> e : folders.entrySet()) {
      TextView t = text("📁   " + e.getKey() + "   " + e.getValue(), 20, -1);
      t.setPadding(dp(16), dp(18), dp(16), dp(18));
      t.setOnClickListener(x -> { folder = e.getKey(); show(); });
      box.addView(t);
    }
    if (all.isEmpty()) box.addView(text("Видео не найдены. Разрешите доступ к видео в настройках приложения.", 16, -1));
  }

  View card(Video v, boolean small) {
    LinearLayout c = new LinearLayout(this);
    c.setOrientation(small ? LinearLayout.VERTICAL : LinearLayout.HORIZONTAL);
    c.setPadding(dp(12), dp(6), 0, dp(6));
    ImageView img = new ImageView(this);
    img.setScaleType(ImageView.ScaleType.CENTER_CROP);
    c.addView(img, dp(140), dp(80));
    pool.execute(() -> {
      try {
        Bitmap bm = getContentResolver().loadThumbnail(v.uri, new Size(320, 180), null);
        runOnUiThread(() -> img.setImageBitmap(bm));
      } catch (Exception ignored) { }
    });
    if (small) {
      ProgressBar bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
      bar.setMax((int) v.duration);
      bar.setProgress(getSharedPreferences("pos", 0).getInt("p" + v.id, 0));
      c.addView(bar, dp(140), dp(8));
      c.addView(text(time(v.duration), 12, -1));
    } else c.addView(text(v.name + "\n" + time(v.duration), 15, -1));
    c.setOnClickListener(x -> startActivity(new Intent(this, PlayerActivity.class)
        .setData(v.uri).putExtra("id", v.id).putExtra("end", v.duration)));
    return c;
  }
}
