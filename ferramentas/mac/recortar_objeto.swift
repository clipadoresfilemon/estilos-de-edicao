import Foundation
import Vision
import CoreImage
// Uso: recortar_objeto <entrada> <saida.png> — mantém as cores do objeto (todos os objetos) e deixa o fundo transparente
let a = CommandLine.arguments
guard let ci = CIImage(contentsOf: URL(fileURLWithPath: a[1])) else { fatalError("sem imagem") }
let req = VNGenerateForegroundInstanceMaskRequest()
let h = VNImageRequestHandler(ciImage: ci, options: [:])
try h.perform([req])
guard let r = req.results?.first else { fatalError("nada encontrado") }
let buf = try r.generateMaskedImage(ofInstances: r.allInstances, from: h, croppedToInstancesExtent: false)
let out = CIImage(cvPixelBuffer: buf)
try CIContext().writePNGRepresentation(of: out, to: URL(fileURLWithPath: a[2]), format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
