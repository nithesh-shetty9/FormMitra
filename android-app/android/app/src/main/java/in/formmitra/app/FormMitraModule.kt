package `in`.formmitra.app

import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.speech.tts.TextToSpeech
import com.facebook.react.bridge.Arguments
import com.facebook.react.bridge.Promise
import com.facebook.react.bridge.ReactApplicationContext
import com.facebook.react.bridge.ReactContextBaseJavaModule
import com.facebook.react.bridge.ReactMethod
import com.facebook.react.modules.core.DeviceEventManagerModule
import java.io.File
import java.io.RandomAccessFile
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.Locale
import java.util.UUID
import kotlin.concurrent.thread

private const val SAMPLE_RATE = 16000
private const val MAX_BYTES = SAMPLE_RATE * 2 * 120
private const val PREFIX = "fm-rec-"

/** Microphone capture (16 kHz mono WAV), speech output and connectivity. */
class FormMitraModule(private val context: ReactApplicationContext) : ReactContextBaseJavaModule(context) {
  @Volatile private var recording = false
  private var worker: Thread? = null
  private var file: File? = null
  private var speech: TextToSpeech? = null
  private val connectivity = context.getSystemService(ConnectivityManager::class.java)

  private val networkCallback = object : ConnectivityManager.NetworkCallback() {
    override fun onAvailable(network: Network) = emitOnline(true)
    override fun onLost(network: Network) = emitOnline(false)
  }

  override fun getName() = "FormMitra"

  override fun initialize() {
    super.initialize()
    connectivity.registerDefaultNetworkCallback(networkCallback)
  }

  override fun invalidate() {
    recording = false
    speech?.shutdown()
    runCatching { connectivity.unregisterNetworkCallback(networkCallback) }
    super.invalidate()
  }

  private fun emitOnline(online: Boolean) {
    if (context.hasActiveReactInstance()) {
      context.getJSModule(DeviceEventManagerModule.RCTDeviceEventEmitter::class.java)
          .emit("formmitraOnline", online)
    }
  }

  @ReactMethod
  fun isOnline(promise: Promise) {
    val capabilities = connectivity.getNetworkCapabilities(connectivity.activeNetwork)
    promise.resolve(capabilities?.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) == true)
  }

  @Synchronized
  @ReactMethod
  fun startRecording(promise: Promise) {
    if (recording) return promise.reject("busy", "Already recording.")
    val minimum = AudioRecord.getMinBufferSize(
        SAMPLE_RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
    val recorder = try {
      AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, SAMPLE_RATE,
          AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, maxOf(minimum, 4096) * 2)
    } catch (e: SecurityException) {
      return promise.reject("permission", "Microphone permission is required.")
    }
    if (recorder.state != AudioRecord.STATE_INITIALIZED) {
      recorder.release()
      return promise.reject("microphone", "The microphone is not available.")
    }
    val target = File(context.cacheDir, "$PREFIX${UUID.randomUUID()}.wav")
    recorder.startRecording()
    recording = true
    file = target
    worker = thread {
      try {
        RandomAccessFile(target, "rw").use { out ->
          out.write(wavHeader(0))
          val buffer = ByteArray(4096)
          var total = 0
          while (recording && total < MAX_BYTES) {
            val read = recorder.read(buffer, 0, buffer.size)
            if (read <= 0) break
            out.write(buffer, 0, read)
            total += read
          }
          out.seek(0)
          out.write(wavHeader(total))
        }
      } finally {
        recorder.stop()
        recorder.release()
      }
    }
    promise.resolve(null)
  }

  @Synchronized
  @ReactMethod
  fun stopRecording(promise: Promise) {
    val target = file ?: return promise.reject("idle", "Nothing is being recorded.")
    finish()
    val result = Arguments.createMap()
    result.putString("uri", "file://${target.absolutePath}")
    result.putDouble("seconds", maxOf(target.length() - 44, 0) / (SAMPLE_RATE * 2.0))
    promise.resolve(result)
  }

  /** Stops any recording and deletes every temporary recording. */
  @Synchronized
  @ReactMethod
  fun purgeAudio(promise: Promise) {
    finish()
    context.cacheDir.listFiles { f -> f.name.startsWith(PREFIX) }?.forEach { it.delete() }
    promise.resolve(null)
  }

  private fun finish() {
    recording = false
    worker?.join(2000)
    worker = null
    file = null
  }

  private fun wavHeader(dataBytes: Int): ByteArray =
      ByteBuffer.allocate(44).order(ByteOrder.LITTLE_ENDIAN).apply {
        put("RIFF".toByteArray()); putInt(36 + dataBytes); put("WAVE".toByteArray())
        put("fmt ".toByteArray()); putInt(16); putShort(1); putShort(1)
        putInt(SAMPLE_RATE); putInt(SAMPLE_RATE * 2); putShort(2); putShort(16)
        put("data".toByteArray()); putInt(dataBytes)
      }.array()

  /** Uses the phone's speech engine. Rejects if it has no voice for the language. */
  @ReactMethod
  fun speak(text: String, language: String, promise: Promise) {
    fun say(engine: TextToSpeech) {
      if (engine.setLanguage(Locale(language, "IN")) < TextToSpeech.LANG_AVAILABLE) {
        promise.reject("no_voice", "This phone has no voice for that language.")
      } else {
        engine.speak(text, TextToSpeech.QUEUE_FLUSH, null, "formmitra")
        promise.resolve(null)
      }
    }
    speech?.let { return say(it) }
    var engine: TextToSpeech? = null
    engine = TextToSpeech(context) { status ->
      val ready = engine
      if (status == TextToSpeech.SUCCESS && ready != null) {
        speech = ready
        say(ready)
      } else {
        promise.reject("no_voice", "Speech output is not available on this phone.")
      }
    }
  }

  @ReactMethod
  fun stopSpeaking() {
    speech?.stop()
  }
}
