import Foundation
import Vision
import CoreImage
import AppKit
// Uso: recortar <entrada.png> <saida.png> — máscara da pessoa (branco = pessoa, transparente = fundo), mesmo tamanho
let a = CommandLine.arguments
let url = URL(fileURLWithPath: a[1])
guard let ci = CIImage(contentsOf: url) else { fatalError("sem imagem") }
let req = VNGeneratePersonSegmentationRequest()
req.qualityLevel = .accurate
req.outputPixelFormat = kCVPixelFormatType_OneComponent8
let h = VNImageRequestHandler(ciImage: ci, options: [:])
try h.perform([req])
guard let buf = req.results?.first?.pixelBuffer else { fatalError("sem resultado") }
var m = CIImage(cvPixelBuffer: buf)
m = m.transformed(by: CGAffineTransform(scaleX: ci.extent.width / m.extent.width, y: ci.extent.height / m.extent.height))
// máscara vira o canal alfa de uma imagem branca
let branco = CIImage(color: CIColor.white).cropped(to: ci.extent)
let f = CIFilter(name: "CIBlendWithMask")!
f.setValue(branco, forKey: kCIInputImageKey)
f.setValue(CIImage(color: CIColor.clear).cropped(to: ci.extent), forKey: kCIInputBackgroundImageKey)
f.setValue(m, forKey: kCIInputMaskImageKey)
let out = f.outputImage!
let ctx = CIContext()
try ctx.writePNGRepresentation(of: out, to: URL(fileURLWithPath: a[2]), format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
