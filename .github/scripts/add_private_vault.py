import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
kt = next(project.rglob("MainActivity.kt"))
source = kt.read_text(encoding="utf-8")

imports = [
    "import android.content.Context",
    "import android.net.Uri",
    "import androidx.compose.material3.OutlinedTextField",
    "import androidx.compose.material.icons.filled.Lock",
    "import androidx.compose.material.icons.filled.Add",
    "import android.security.keystore.KeyGenParameterSpec",
    "import android.security.keystore.KeyProperties",
    "import java.io.File",
    "import java.io.FileOutputStream",
    "import java.security.KeyStore",
    "import java.security.MessageDigest",
    "import javax.crypto.Cipher",
    "import javax.crypto.CipherOutputStream",
    "import javax.crypto.KeyGenerator",
    "import javax.crypto.spec.GCMParameterSpec",
    "import java.security.SecureRandom",
]
for imp in imports:
    if imp not in source:
        pos = source.find("\n", source.find("package "))
        source = source[:pos+1] + imp + "\n" + source[pos+1:]

if "private fun anixVaultKey()" not in source:
    helpers = r"""
private fun anixVaultKey(): java.security.Key {
    val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
    val existing = store.getKey("anix_private_vault", null)
    if (existing != null) return existing
    val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
    generator.init(KeyGenParameterSpec.Builder(
        "anix_private_vault",
        KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
    ).setBlockModes(KeyProperties.BLOCK_MODE_GCM)
     .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
     .setRandomizedEncryptionRequired(true)
     .build())
    return generator.generateKey()
}

private fun anixVaultEncrypt(context: Context, uri: Uri): String {
    val directory = File(context.filesDir, "private_vault").apply { mkdirs() }
    val target = File(directory, "vault_" + System.currentTimeMillis() + ".anix")
    val cipher = Cipher.getInstance("AES/GCM/NoPadding")
    cipher.init(Cipher.ENCRYPT_MODE, anixVaultKey())
    FileOutputStream(target).use { output ->
        output.write(cipher.iv)
        CipherOutputStream(output, cipher).use { encrypted ->
            context.contentResolver.openInputStream(uri)?.use { input ->
                input.copyTo(encrypted)
            } ?: throw IllegalStateException("Не удалось открыть файл")
        }
    }
    return target.name
}

@Composable
private fun PrivateVaultSection() {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("anix_private_vault", Context.MODE_PRIVATE) }
    var pin by remember { mutableStateOf("") }
    var unlocked by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var files by remember { mutableStateOf(File(context.filesDir, "private_vault").listFiles()?.filter { it.isFile } ?: emptyList()) }
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null && unlocked) {
            runCatching { anixVaultEncrypt(context, uri) }
                .onSuccess { message = "Файл зашифрован и сохранён"; files = File(context.filesDir, "private_vault").listFiles()?.filter { it.isFile } ?: emptyList() }
                .onFailure { message = "Не удалось сохранить файл: " + (it.message ?: "ошибка") }
        }
    }
    Card(
        colors = CardDefaults.cardColors(containerColor = SurfaceDark),
        shape = RoundedCornerShape(18.dp),
        modifier = Modifier.fillMaxWidth().padding(bottom = 14.dp)
    ) {
        Column(Modifier.padding(16.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Default.Lock, null, tint = MaterialTheme.colorScheme.primary)
                Spacer(Modifier.width(9.dp))
                Text("Приватное хранилище", color = Color.White, fontWeight = FontWeight.SemiBold)
            }
            Text("Файлы сохраняются в памяти приложения в зашифрованном виде.", color = Muted, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 6.dp, bottom = 10.dp))
            if (!unlocked) {
                OutlinedTextField(
                    value = pin,
                    onValueChange = { if (it.length <= 8 && it.all(Char::isDigit)) pin = it },
                    label = { Text("PIN-код (4–8 цифр)") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                Button(onClick = {
                    if (pin.length !in 4..8) {
                        message = "Введи PIN-код из 4–8 цифр"
                    } else {
                        val salt = prefs.getString("salt", null) ?: ByteArray(16).also { SecureRandom().nextBytes(it) }.joinToString("") { "%02x".format(it) }.also { prefs.edit().putString("salt", it).apply() }
                        val digest = MessageDigest.getInstance("SHA-256").digest((salt + pin).toByteArray()).joinToString("") { "%02x".format(it) }
                        val saved = prefs.getString("pin_hash", null)
                        if (saved == null) {
                            prefs.edit().putString("pin_hash", digest).apply()
                            unlocked = true
                            message = "PIN-код создан"
                        } else if (MessageDigest.isEqual(saved.toByteArray(), digest.toByteArray())) {
                            unlocked = true
                            message = "Хранилище разблокировано"
                        } else message = "Неверный PIN-код"
                        pin = ""
                    }
                }, modifier = Modifier.fillMaxWidth().padding(top = 8.dp)) {
                    Text(if (prefs.contains("pin_hash")) "Разблокировать" else "Создать PIN-код")
                }
            } else {
                Text("Файлов в хранилище: " + files.size, color = Color.White)
                Button(onClick = { picker.launch(arrayOf("video/*", "audio/*", "image/*")) }, modifier = Modifier.fillMaxWidth().padding(top = 8.dp)) {
                    Icon(Icons.Default.Add, null)
                    Spacer(Modifier.width(7.dp))
                    Text("Добавить файл")
                }
                files.forEachIndexed { index, file ->
                    Row(Modifier.fillMaxWidth().padding(top = 7.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text("Зашифрованный файл " + (index + 1), color = Color.White, modifier = Modifier.weight(1f))
                        TextButton(onClick = {
                            file.delete()
                            files = File(context.filesDir, "private_vault").listFiles()?.filter { it.isFile } ?: emptyList()
                        }) { Text("Удалить") }
                    }
                }
                TextButton(onClick = { unlocked = false; pin = "" }, modifier = Modifier.align(Alignment.End)) { Text("Заблокировать") }
            }
            if (message.isNotBlank()) Text(message, color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 8.dp))
        }
    }
}
"""
    # Insert helper before SettingsScreen so all declarations remain top-level.
    marker = "@Composable private fun SettingsScreen("
    idx = source.find(marker)
    if idx < 0:
        marker = "@Composable\nprivate fun SettingsScreen("
        idx = source.find(marker)
    if idx < 0:
        raise SystemExit("SettingsScreen declaration not found")
    source = source[:idx] + helpers + "\n\n" + source[idx:]

# Add the vault card inside the settings screen.
marker = "@Composable private fun SettingsScreen("
idx = source.find(marker)
if idx < 0:
    marker = "@Composable\nprivate fun SettingsScreen("
    idx = source.find(marker)
if idx < 0:
    raise SystemExit("SettingsScreen declaration not found after helper insertion")
brace = source.find("{", idx)
if "PrivateVaultSection()" not in source[brace:brace+400]:
    source = source[:brace+1] + "\n    PrivateVaultSection()\n" + source[brace+1:]

kt.write_text(source, encoding="utf-8")
print("Added a PIN-gated encrypted private vault with local AES-GCM storage.")

# Add an in-app restore action: decrypt a selected vault item directly into a user-chosen document.
if "private fun anixVaultDecrypt(" not in source:
    source = source.replace(
        'private fun anixVaultEncrypt(context: Context, uri: Uri): String {',
        '''private fun anixVaultDecrypt(context: Context, encryptedFile: File, destination: Uri) {
    FileInputStream(encryptedFile).use { input ->
        val iv = ByteArray(12)
        var offset = 0
        while (offset < iv.size) {
            val count = input.read(iv, offset, iv.size - offset)
            if (count < 0) throw IllegalStateException("Повреждённый файл хранилища")
            offset += count
        }
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, anixVaultKey(), GCMParameterSpec(128, iv))
        CipherInputStream(input, cipher).use { decrypted ->
            context.contentResolver.openOutputStream(destination, "wt")?.use { output ->
                decrypted.copyTo(output)
            } ?: throw IllegalStateException("Не удалось создать файл")
        }
    }
}

private fun anixVaultEncrypt(context: Context, uri: Uri): String {'''
    )
    for imp in ["import java.io.FileInputStream", "import javax.crypto.CipherInputStream"]:
        if imp not in source:
            pos = source.find("\\n", source.find("package "))
            source = source[:pos+1] + imp + "\\n" + source[pos+1:]

if "restorePicker" not in source:
    anchor = '    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->'
    replacement = '''    var pendingRestore by remember { mutableStateOf<File?>(null) }
    val restorePicker = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/octet-stream")) { uri ->
        val selected = pendingRestore
        if (uri != null && selected != null) {
            runCatching { anixVaultDecrypt(context, selected, uri) }
                .onSuccess { message = "Файл восстановлен в выбранное место" }
                .onFailure { message = "Не удалось восстановить файл: " + (it.message ?: "ошибка") }
        }
        pendingRestore = null
    }
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->'''
    if anchor not in source:
        raise SystemExit("Vault document picker anchor not found")
    source = source.replace(anchor, replacement, 1)

old = '''                        Text("Зашифрованный файл " + (index + 1), color = Color.White, modifier = Modifier.weight(1f))
                        TextButton(onClick = {
                            file.delete()
                            files = File(context.filesDir, "private_vault").listFiles()?.filter { it.isFile } ?: emptyList()
                        }) { Text("Удалить") }'''
new = '''                        Text("Зашифрованный файл " + (index + 1), color = Color.White, modifier = Modifier.weight(1f))
                        TextButton(onClick = {
                            pendingRestore = file
                            restorePicker.launch("anix_restored_file_" + (index + 1) + ".bin")
                        }) { Text("Восстановить") }
                        TextButton(onClick = {
                            file.delete()
                            files = File(context.filesDir, "private_vault").listFiles()?.filter { it.isFile } ?: emptyList()
                        }) { Text("Удалить") }'''
if old not in source:
    raise SystemExit("Vault file row anchor not found")
source = source.replace(old, new, 1)


kt.write_text(source, encoding="utf-8")
print("Added authenticated AES-GCM restore to a user-selected document.")
