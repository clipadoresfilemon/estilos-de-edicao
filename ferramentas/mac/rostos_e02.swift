// Detecta o rosto principal (o maior) em cada imagem de uma pasta, com o Vision do macOS.
// Uso: rostos <pasta com q0001.jpg…> <saida.json> — grava [{"i":1,"x":..,"y":..,"w":..,"h":..}] em fração da imagem,
// com y medido (roll = inclinação do rosto em radianos; deitado ≈ ±1,57)
// com y medido de CIMA para baixo (topo do rosto). Sem rosto: o item fica sem x/y/w/h.
import Foundation
import Vision
let a = CommandLine.arguments
let fm = FileManager.default
let arqs = try fm.contentsOfDirectory(atPath: a[1]).filter { $0.hasSuffix(".jpg") }.sorted()
var out: [[String: Any]] = []
for (k, nome) in arqs.enumerated() {
    let url = URL(fileURLWithPath: a[1]).appendingPathComponent(nome)
    let req = VNDetectFaceRectanglesRequest()
    req.revision = VNDetectFaceRectanglesRequestRevision3
    let h = VNImageRequestHandler(url: url, options: [:])
    try? h.perform([req])
    var item: [String: Any] = ["i": k + 1]
    if let f = (req.results ?? []).max(by: { $0.boundingBox.width * $0.boundingBox.height < $1.boundingBox.width * $1.boundingBox.height }) {
        let b = f.boundingBox
        item["x"] = b.origin.x; item["y"] = 1 - b.origin.y - b.height; item["w"] = b.width; item["h"] = b.height
        if let r = f.roll { item["roll"] = r.doubleValue }
    }
    out.append(item)
}
let d = try JSONSerialization.data(withJSONObject: out)
try d.write(to: URL(fileURLWithPath: a[2]))
print("\(arqs.count) quadros, \(out.filter { $0["x"] != nil }.count) com rosto")
