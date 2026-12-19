# Encodes a PNG folder to H.264 MP4 at 60 fps with Blender's built-in FFmpeg. Optional third argument: a WAV added as AAC audio.
# SPDX-License-Identifier: GPL-3.0-or-later. Copyright (C) 2026 Dotmoss.
import bpy,sys
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];src,dst=Path(a[0]).resolve(),Path(a[1]).resolve();wav=a[2] if len(a)>2 else None;s=bpy.context.scene;q=s.sequence_editor_create();fs=sorted(src.glob('*.png'));st=q.strips.new_image('v',str(fs[0]),1,1)
for f in fs[1:]:st.elements.append(f.name)
try:st.frame_final_duration=len(fs)
except Exception:st.duration=len(fs)
s.frame_start=1;s.frame_end=len(fs);r=s.render;im=bpy.data.images.load(str(fs[0]));r.resolution_x,r.resolution_y=im.size;r.resolution_percentage=100;r.fps=60;s.view_settings.view_transform='Standard';r.use_stamp=False
for a in dir(r):
    if a.startswith('use_stamp_'):setattr(r,a,False)
r.image_settings.media_type='VIDEO';r.image_settings.file_format='FFMPEG';r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264';r.ffmpeg.constant_rate_factor='HIGH';r.ffmpeg.audio_codec='NONE'
if wav:q.strips.new_sound('a',str(Path(wav).resolve()),2,1);r.ffmpeg.audio_codec='AAC';r.ffmpeg.audio_bitrate=192;r.ffmpeg.audio_mixrate=48000;r.ffmpeg.audio_channels='STEREO'
r.filepath=str(dst);bpy.ops.render.render(animation=True)
c=bpy.data.movieclips.load(str(dst));print('VIDEO',tuple(c.size),round(c.fps,3),c.frame_duration)
