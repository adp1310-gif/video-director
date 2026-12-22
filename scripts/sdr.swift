// Apple's own HDR to SDR conversion. args: file outdir start count fps
import AVFoundation
import CoreImage
import ImageIO
let a=CommandLine.arguments; let asset=AVURLAsset(url:URL(fileURLWithPath:a[1])); let out=a[2]
let g=AVAssetImageGenerator(asset:asset); g.appliesPreferredTrackTransform=true; g.requestedTimeToleranceBefore = .zero; g.requestedTimeToleranceAfter = .zero
if #available(macOS 15.0,*) { g.dynamicRangePolicy = .forceSDR }
let dur=CMTimeGetSeconds(asset.duration); let s=Double(a[3])!, n=Int(a[4])!, fps=Double(a[5])!
for i in 0..<n {
  let t=min(s+Double(i)/fps+0.001,dur-0.02)
  do { let im=try g.copyCGImage(at:CMTime(seconds:t,preferredTimescale:90000),actualTime:nil)
    let cs=CGColorSpace(name:CGColorSpace.sRGB)!
    let cx=CGContext(data:nil,width:im.width,height:im.height,bitsPerComponent:8,bytesPerRow:0,space:cs,bitmapInfo:CGImageAlphaInfo.noneSkipLast.rawValue)!
    cx.draw(im,in:CGRect(x:0,y:0,width:im.width,height:im.height))
    let d=CGImageDestinationCreateWithURL(URL(fileURLWithPath:out+String(format:"/%03d.jpg",i)) as CFURL,"public.jpeg" as CFString,1,nil)!
    CGImageDestinationAddImage(d,cx.makeImage()!,[kCGImageDestinationLossyCompressionQuality:0.93] as CFDictionary); CGImageDestinationFinalize(d)
  } catch { print("fail",i,error.localizedDescription) }
}
