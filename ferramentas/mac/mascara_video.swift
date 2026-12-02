// Máscara da pessoa no vídeo inteiro (Vision do macOS, VNGeneratePersonSegmentationRequest).
// Uso: mascara_video <entrada.mp4> <saida.mp4> [largura=960] [altura=540] [qualidade=accurate|balanced]
// Saída: vídeo H.264 em tons de cinza (branco = pessoa), mesmo fps e mesmo número de quadros da entrada.
// - O mesmo request é reaproveitado entre quadros (o Vision usa o quadro anterior e fica estável no tempo).
// - Nos cortes secos do bruto (pulo de imagem isolado), o request e a suavização recomeçam (sem fantasma do plano anterior).
// - Borda suavizada (desfoque gaussiano pequeno na máscara) e oscilação suavizada no tempo
//   (média com o quadro anterior, mais forte onde a diferença é pequena: tremida some, mão rápida acompanha).
import Foundation
import AVFoundation
import Vision
import CoreImage
import CoreVideo

let a = CommandLine.arguments
guard a.count >= 3 else { print("uso: mascara_video entrada.mp4 saida.mp4 [w] [h] [accurate|balanced]"); exit(1) }
let entrada = URL(fileURLWithPath: a[1])
let saida = URL(fileURLWithPath: a[2])
let W = a.count > 3 ? Int(a[3])! : 960
let H = a.count > 4 ? Int(a[4])! : 540
let qualidade = a.count > 5 ? a[5] : "accurate"
try? FileManager.default.removeItem(at: saida)

let asset = AVURLAsset(url: entrada)
let sem = DispatchSemaphore(value: 0)
var trilha: AVAssetTrack?
var fps: Float = 30
var total: Int = 0
Task {
    let ts = try await asset.loadTracks(withMediaType: .video)
    trilha = ts.first
    if let t = trilha {
        fps = try await t.load(.nominalFrameRate)
        let d = try await asset.load(.duration)
        total = Int((d.seconds * Double(fps)).rounded())
    }
    sem.signal()
}
sem.wait()
guard let track = trilha else { fatalError("sem trilha de vídeo") }

let reader = try AVAssetReader(asset: asset)
let rOut = AVAssetReaderTrackOutput(track: track, outputSettings: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
])
rOut.alwaysCopiesSampleData = false
reader.add(rOut)

let writer = try AVAssetWriter(outputURL: saida, fileType: .mp4)
let wIn = AVAssetWriterInput(mediaType: .video, outputSettings: [
    AVVideoCodecKey: AVVideoCodecType.h264,
    AVVideoWidthKey: W, AVVideoHeightKey: H,
    AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 6_000_000, AVVideoMaxKeyFrameIntervalKey: 30],
])
wIn.expectsMediaDataInRealTime = false
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: wIn, sourcePixelBufferAttributes: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
    kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H,
])
writer.add(wIn)
reader.startReading()
writer.startWriting()
writer.startSession(atSourceTime: .zero)

func novoRequest() -> VNGeneratePersonSegmentationRequest {
    let r = VNGeneratePersonSegmentationRequest()
    r.qualityLevel = qualidade == "balanced" ? .balanced : .accurate
    r.outputPixelFormat = kCVPixelFormatType_OneComponent8
    return r
}
var req = novoRequest()
var seq = VNSequenceRequestHandler()
// detecção de corte: miniatura 96x54 em cinza; corte = diferença média > 5,5 (0-255) e > 3x a do quadro anterior
let TW = 96, TH = 54
var mini = [UInt8](repeating: 0, count: TW * TH)
var miniAnt = [UInt8](repeating: 0, count: TW * TH)
var difAnt: Float = 0
var cortes: [Int] = []
let ctx = CIContext(options: [.workingColorSpace: NSNull(), .outputColorSpace: NSNull()])

var anterior = [Float](repeating: 0, count: W * H)
var temAnterior = false
var gray = [UInt8](repeating: 0, count: W * H)
var n = 0
let t0 = Date()
let rect = CGRect(x: 0, y: 0, width: W, height: H)

while let sb = rOut.copyNextSampleBuffer() {
    guard let px = CMSampleBufferGetImageBuffer(sb) else { continue }
    let pts = CMSampleBufferGetPresentationTimeStamp(sb)
    let ci = CIImage(cvPixelBuffer: px)
    let miniImg = ci.transformed(by: CGAffineTransform(scaleX: CGFloat(TW) / ci.extent.width, y: CGFloat(TH) / ci.extent.height))
    mini.withUnsafeMutableBytes { p in
        ctx.render(miniImg, toBitmap: p.baseAddress!, rowBytes: TW, bounds: CGRect(x: 0, y: 0, width: TW, height: TH), format: .L8, colorSpace: nil)
    }
    if n > 0 {
        var soma: Float = 0
        for i in 0..<(TW * TH) { soma += abs(Float(mini[i]) - Float(miniAnt[i])) }
        let dif = soma / Float(TW * TH)
        if dif > 5.5 && dif > 3 * difAnt {
            req = novoRequest(); seq = VNSequenceRequestHandler(); temAnterior = false
            cortes.append(n)
        }
        difAnt = dif
    }
    swap(&mini, &miniAnt)
    try seq.perform([req], on: px)
    guard let mbuf = req.results?.first?.pixelBuffer else { fatalError("sem máscara no quadro \(n)") }
    var m = CIImage(cvPixelBuffer: mbuf)
    m = m.transformed(by: CGAffineTransform(scaleX: CGFloat(W) / m.extent.width, y: CGFloat(H) / m.extent.height))
    // borda macia: desfoque gaussiano de 1,5 px (na escala de saída)
    m = m.clampedToExtent().applyingGaussianBlur(sigma: 1.5).cropped(to: rect)
    // lê a máscara (1 canal) em memória
    gray.withUnsafeMutableBytes { p in
        ctx.render(m, toBitmap: p.baseAddress!, rowBytes: W, bounds: rect, format: .L8, colorSpace: nil)
    }
    // suavização no tempo: peso do anterior cai quando a mudança é grande (movimento real)
    for i in 0..<(W * H) {
        let v = Float(gray[i]) / 255
        if temAnterior {
            let d = abs(v - anterior[i])
            let k: Float = d < 0.15 ? 0.45 : (d < 0.4 ? 0.2 : 0.0)  // peso do quadro anterior
            anterior[i] = v * (1 - k) + anterior[i] * k
        } else {
            anterior[i] = v
        }
    }
    temAnterior = true
    // escreve como BGRA cinza
    var out: CVPixelBuffer?
    CVPixelBufferPoolCreatePixelBuffer(nil, adaptor.pixelBufferPool!, &out)
    guard let ob = out else { fatalError("sem buffer") }
    CVPixelBufferLockBaseAddress(ob, [])
    let base = CVPixelBufferGetBaseAddress(ob)!.assumingMemoryBound(to: UInt8.self)
    let rb = CVPixelBufferGetBytesPerRow(ob)
    for y in 0..<H {
        let row = base + y * rb
        for x in 0..<W {
            let g = UInt8(max(0, min(255, anterior[y * W + x] * 255 + 0.5)))
            row[x * 4] = g; row[x * 4 + 1] = g; row[x * 4 + 2] = g; row[x * 4 + 3] = 255
        }
    }
    CVPixelBufferUnlockBaseAddress(ob, [])
    while !wIn.isReadyForMoreMediaData { usleep(2000) }
    adaptor.append(ob, withPresentationTime: pts)
    n += 1
    if n % 100 == 0 {
        let el = Date().timeIntervalSince(t0)
        print(String(format: "%d/%d quadros  %.1f s  (%.2f s/quadro)", n, total, el, el / Double(n)))
        fflush(stdout)
    }
}
wIn.markAsFinished()
let s2 = DispatchSemaphore(value: 0)
writer.finishWriting { s2.signal() }
s2.wait()
if writer.status != .completed { print("erro ao gravar: \(String(describing: writer.error))"); exit(1) }
print("cortes detectados (quadro): \(cortes)")
print(String(format: "pronto: %d quadros em %.1f s -> %@", n, Date().timeIntervalSince(t0), saida.path))
