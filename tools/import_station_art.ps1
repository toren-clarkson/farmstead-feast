param([string]$Source = 'source\station-atlas.png', [ValidateSet('all','atlas','crafting_table','heating','camp_oven','nether_star_board','fermenting_jar')][string]$Station = 'all')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$projectRoot = Split-Path -Parent $PSScriptRoot
$artRoot = Join-Path $projectRoot 'artwork'
$referenceRoot = Join-Path $projectRoot 'full repos\crop-and-kettle\cnk\assets\cnk.book\textures\icon\item'
New-Item -ItemType Directory -Path (Join-Path $artRoot 'stations') -Force | Out-Null
Add-Type -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Collections,System.Runtime,System.Private.Windows.GdiPlus,System.Private.Windows.Core -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
public static class CookbookArtImport {
  public static void Import(string sourcePath, string[] references, string outputRoot, string station) {
    var colors = new Dictionary<int, Color>();
    foreach (var path in references) using (var image = new Bitmap(path)) {
      for (int y=0;y<image.Height;y++) for(int x=0;x<image.Width;x++) {
        Color p=image.GetPixel(x,y); if(p.A>=128) colors[p.ToArgb()]=Color.FromArgb(255,p.R,p.G,p.B);
      }
    }
    int cells=station=="heating"?3:station=="atlas"?2:1;
    using(var source = new Bitmap(sourcePath)) for(int cell=0;cell<cells;cell++) {
      int left=cell*source.Width/cells, right=(cell+1)*source.Width/cells;
      int minX=right,maxX=left,minY=source.Height,maxY=0;
      for(int y=0;y<source.Height;y++) for(int x=left;x<right;x++) if(source.GetPixel(x,y).A>=128) {
        minX=Math.Min(minX,x);maxX=Math.Max(maxX,x);minY=Math.Min(minY,y);maxY=Math.Max(maxY,y);
      }
      int width=maxX-minX+1,height=maxY-minY+1;
      double scale=Math.Min(56.0/width,56.0/height);
      int w=(int)Math.Round(width*scale),h=(int)Math.Round(height*scale);
      using(var result=new Bitmap(64,64,PixelFormat.Format32bppArgb)) {
        for(int y=0;y<h;y++) for(int x=0;x<w;x++) {
          int sx=minX+Math.Min(width-1,(int)((x+0.5)*width/w));
          int sy=minY+Math.Min(height-1,(int)((y+0.5)*height/h));
          Color pixel=source.GetPixel(sx,sy); if(pixel.A<128) continue;
          int best=int.MaxValue;Color selected=Color.Transparent;
          foreach(Color p in colors.Values) {
            int dr=pixel.R-p.R,dg=pixel.G-p.G,db=pixel.B-p.B;
            int distance=dr*dr+dg*dg+db*db;
            if(distance<best){best=distance;selected=p;}
          }
          result.SetPixel((64-w)/2+x,(64-h)/2+y,selected);
        }
        result.Save(System.IO.Path.Combine(outputRoot,station=="heating"?new string[]{"furnace.png","smoker.png","campfire.png"}[cell]:station=="atlas"?(cell==0?"pan.png":"crafting_table.png"):station+".png"),ImageFormat.Png);
      }
    }
  }
}
'@
$references = @('cooking_pot.png','cutting_board.png','mixing_bowl.png') | ForEach-Object { Join-Path $referenceRoot $_ }
if ($Station -eq 'all') {
  [CookbookArtImport]::Import((Join-Path $artRoot 'source\station-atlas.png'), $references, (Join-Path $artRoot 'stations'), 'atlas')
  [CookbookArtImport]::Import((Join-Path $artRoot 'source\crafting-table-cube.png'), $references, (Join-Path $artRoot 'stations'), 'crafting_table')
} else {
  [CookbookArtImport]::Import((Join-Path $artRoot $Source), $references, (Join-Path $artRoot 'stations'), $Station)
}
Write-Output 'Imported transparent 64x64 artwork with nearest-neighbor pixels and the original cookbook palette.'

