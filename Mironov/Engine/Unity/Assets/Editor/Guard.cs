using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

public static class Guard
{
    const string Model = "Assets/Art/Guard.fbx";
    const string Folder = "Assets/GuardData/";
    const string Scene = "Assets/Guard.unity";
    static readonly string[] Channels = {"BaseColor","Metal","Roughness","Normal","AO","Emissive","Opacity"};

    static void Check(bool test, string reason)
    {
        if (!test) throw new InvalidOperationException(reason);
    }

    static Material Surface(string name, Shader shader)
    {
        string path = Folder + name + ".mat";
        var m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (!m) AssetDatabase.CreateAsset(m = new Material(shader), path);
        m.shader = shader;
        EditorUtility.SetDirty(m);
        return m;
    }

    static Material Tile(string id, Shader shader)
    {
        var m = Surface("Tile" + id, shader);
        foreach (var channel in Channels)
        {
            string path = $"Assets/Art/{channel}.{id}.png";
            var t = AssetImporter.GetAtPath(path) as TextureImporter;
            Check(t, "Нет карты " + path);
            var type=channel=="Normal" ? TextureImporterType.NormalMap : TextureImporterType.Default;
            bool srgb=channel=="BaseColor" || channel=="Emissive";
            if (t.maxTextureSize!=8192 || t.npotScale!=TextureImporterNPOTScale.None ||
                t.textureCompression!=TextureImporterCompression.Uncompressed || t.sRGBTexture!=srgb ||
                t.textureType!=type || t.wrapMode!=TextureWrapMode.Repeat)
            {
                t.textureType=type;
                t.sRGBTexture=srgb;
                t.npotScale=TextureImporterNPOTScale.None;
                t.wrapMode=TextureWrapMode.Repeat;
                t.maxTextureSize=8192;
                t.textureCompression=TextureImporterCompression.Uncompressed;
                t.SaveAndReimport();
            }
            var map = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            Check(map && map.wrapMode == TextureWrapMode.Repeat, path);
            m.SetTexture("_" + channel, map);
        }
        return m;
    }

    static void Sun(string name, Vector3 direction, Color color, float intensity, bool shadows = false)
    {
        var light = new GameObject(name).AddComponent<Light>();
        light.type = LightType.Directional;
        light.transform.rotation = Quaternion.LookRotation(direction.normalized);
        light.color = color;
        light.intensity = intensity;
        light.shadows = shadows ? LightShadows.Soft : LightShadows.None;
        light.shadowBias = .018f;
        light.shadowNormalBias = .17f;
    }

    static void Capture(Camera camera, string file = "Guard")
    {
        if (SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null)
        {
            Debug.LogWarning("Guard: для PNG необходим запуск без -nographics.");
            return;
        }
        const int W=1200, H=1500;
        var previous = RenderTexture.active;
        var asyncShaders = ShaderUtil.allowAsyncCompilation;
        ShaderUtil.allowAsyncCompilation = false;
        var rt = RenderTexture.GetTemporary(W,H,24,RenderTextureFormat.ARGB32);
        var image = new Texture2D(W,H,TextureFormat.RGB24,false);
        try
        {
            camera.targetTexture = rt;
            camera.Render();
            RenderTexture.active = rt;
            image.ReadPixels(new Rect(0,0,W,H),0,0);
            image.Apply();
            File.WriteAllBytes(file+".png", image.EncodeToPNG());
            var pixels = image.GetPixels32();
            int pink = pixels.Count(x=>x.r>240 && x.g<20 && x.b>240);
            Check(pink < pixels.Length/100, "Ошибка шейдера при рендере.");
            if (file=="Guard") Check(pixels.Any(x=>x.r>120 && x.r>x.b*1.1f), "Нет тёплых деталей в кадре.");
            Debug.Log($"Guard: {file}.png pinkPixels={pink}");
        }
        finally
        {
            ShaderUtil.allowAsyncCompilation = asyncShaders;
            camera.targetTexture = null;
            RenderTexture.active = previous;
            RenderTexture.ReleaseTemporary(rt);
            Object.DestroyImmediate(image);
        }
    }

    static Vector3[] Baked(SkinnedMeshRenderer skin)
    {
        var mesh = new Mesh();
        skin.BakeMesh(mesh,false);
        var points = mesh.vertices.Select(v=>skin.transform.rotation*v + skin.transform.position).ToArray();
        Object.DestroyImmediate(mesh);
        return points;
    }

    // В каждой точке времени сравниваем положение всех вершин с предыдущей позой.
    static void InspectLoop(GameObject hero, AnimationClip clip, SkinnedMeshRenderer[] skins, Camera camera)
    {
        var frames = Mathf.RoundToInt(clip.length*clip.frameRate);
        var results = new List<string>{"frame,time_s,mesh,step_m,from_start_m"};
        var initial = new Vector3[skins.Length][];
        var last = new Vector3[skins.Length][];
        float maxStep=0, maxSeam=0;
        for (int i=0;i<=frames;i++)
        {
            float t=i/clip.frameRate;
            clip.SampleAnimation(hero,t);
            for (int j=0;j<skins.Length;j++)
            {
                var now=Baked(skins[j]);
                if (i==0) last[j]=initial[j]=now;
                float step=0, drift=0;
                for (int k=0;k<now.Length;k++)
                {
                    step=Mathf.Max(step,(now[k]-last[j][k]).sqrMagnitude);
                    drift=Mathf.Max(drift,(now[k]-initial[j][k]).sqrMagnitude);
                }
                step=Mathf.Sqrt(step);
                drift=Mathf.Sqrt(drift);
                Check(!float.IsNaN(step) && !float.IsInfinity(step),"Ошибка деформации "+skins[j].name);
                maxStep=Mathf.Max(maxStep,step);
                if (i==frames) maxSeam=Mathf.Max(maxSeam,drift);
                results.Add(FormattableString.Invariant($"{i},{t:F6},{skins[j].name},{step:F7},{drift:F7}"));
                last[j]=now;
            }
            if (i==0 || i==frames) Capture(camera,i==0?"LoopStart":"LoopEnd");
        }
        File.WriteAllLines("Loop.csv",results);
        Debug.Log($"Guard: samples={frames+1} meshes={skins.Length} maxStep={maxStep} m maxSeam={maxSeam} m");
        Check(maxSeam<.005f,"Нарушена цикличность деформации.");
        clip.SampleAnimation(hero,0);
    }

    static void Views(Camera camera, Vector3 center, float h, float front)
    {
        var tr=camera.transform;
        var pos=tr.position;
        var rot=tr.rotation;
        camera.orthographic=true;
        camera.orthographicSize=.606f*h;
        foreach (var direction in new[]{Vector3.forward*front,Vector3.right,-Vector3.forward*front})
        {
            tr.position=center+direction*3*h;
            tr.LookAt(center);
            Capture(camera,direction.x!=0?"Side":direction.z==front?"Front":"Back");
        }
        camera.orthographic=false;
        tr.SetPositionAndRotation(pos,rot);
    }

    static void ActionScene(GameObject hero, Camera camera, GameObject ground, float front,
        Dictionary<string,Material> tiles)
    {
        const string path="Assets/Art/Action.fbx";
        const string output="Assets/Action.unity";
        var source=AssetDatabase.LoadAssetAtPath<GameObject>(path);
        if (!source)
        {
            Debug.LogWarning("Guard: Action.fbx отсутствует, создан только Guard.unity.");
            return;
        }
        Object.DestroyImmediate(hero);
        var actor=(GameObject)PrefabUtility.InstantiatePrefab(source);
        PrefabUtility.UnpackPrefabInstance(actor,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
        var used=new HashSet<string>();
        var renderers=actor.GetComponentsInChildren<Renderer>();
        Check(renderers.Length>0,"В Action.fbx нет геометрии.");
        var box=renderers[0].bounds;
        foreach(var r in renderers)
        {
            box.Encapsulate(r.bounds);
            r.sharedMaterials=r.sharedMaterials.Select(m=>{
                var id=Regex.Match(m.name,@"1\d{3}").Value;
                Check(tiles.ContainsKey(id),"Нет материала для "+m.name);
                used.Add(id);
                return tiles[id];
            }).ToArray();
        }
        Check(used.SetEquals(tiles.Keys),"В Action.fbx есть пропущенные тайлы.");
        Check(box.size.y>1.3f && box.size.y<3f,"Неверный масштаб Action.fbx.");
        ground.transform.position=Vector3.up*(box.min.y-.002f);
        // Запас на перспективу и ширину взмаха меча при портретном кадре 4:5.
        var view=new Vector3(-.25f,-.062f,front).normalized;
        camera.transform.position=box.center+view*5;
        camera.transform.LookAt(box.center);
        float d=0;
        float tangent=Mathf.Tan(camera.fieldOfView*Mathf.Deg2Rad*.5f);
        for(int i=0;i<8;i++)
        {
            var p=Vector3.Scale(box.extents,new Vector3((i&1)==0?-1:1,(i&2)==0?-1:1,(i&4)==0?-1:1));
            var v=camera.transform.InverseTransformDirection(p);
            d=Mathf.Max(d,Mathf.Max(Mathf.Abs(v.x)/.8f,Mathf.Abs(v.y))*1.07f/tangent-v.z);
        }
        camera.transform.position=box.center+view*d;
        var scene=actor.scene;
        Check(EditorSceneManager.SaveScene(scene,output),"Не удалось сохранить Action.unity.");
        EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(Scene,true),new EditorBuildSettingsScene(output,true)};
        Capture(camera,"Action");
        Debug.Log($"ACTION_OK tiles={used.Count} bounds={box}");
        EditorSceneManager.OpenScene(Scene);
    }

    [MenuItem("Guard/Build")]
    public static void Build()
    {
        if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
        AssetDatabase.Refresh();
        var shader=Shader.Find("Guard/UDIM");
        Check(shader && !ShaderUtil.ShaderHasError(shader), "Шейдер Guard/UDIM не скомпилирован.");
        var importer = AssetImporter.GetAtPath(Model) as ModelImporter;
        Check(importer, "Положите Guard.fbx и карты в Assets/Art.");
        importer.animationType = ModelImporterAnimationType.Generic;
        importer.animationCompression = ModelImporterAnimationCompression.Off;
        importer.importAnimation = true;
        importer.importTangents = ModelImporterTangents.CalculateMikk;
        importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
        if (importer.clipAnimations.Length==0) importer.SaveAndReimport();
        var clips = importer.defaultClipAnimations;
        Check(clips.Length>0, "В FBX отсутствуют ключи.");
        foreach (var part in clips) part.loopTime = true;
        if (importer.clipAnimations.Length==0) { importer.clipAnimations = clips; importer.SaveAndReimport(); }
        if (importer.clipAnimations.Length==0) importer.SaveAndReimport();

        var clip = AssetDatabase.LoadAllAssetsAtPath(Model).OfType<AnimationClip>()
            .Where(x=>!x.name.StartsWith("__preview__")).OrderByDescending(x=>x.length).First();
        Debug.Log($"Guard: clip={clip.name}, length={clip.length}, fps={clip.frameRate}, loop={clip.isLooping}");
        Check(clip.isLooping && Mathf.Abs(clip.length-5)<.004f && Mathf.Abs(clip.frameRate-30)<.01f, "Ожидается цикл 5 с, 30 fps.");
        if (!AssetDatabase.IsValidFolder("Assets/GuardData")) AssetDatabase.CreateFolder("Assets","GuardData");

        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var hero = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Model));
        PrefabUtility.UnpackPrefabInstance(hero, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
        var skins = hero.GetComponentsInChildren<SkinnedMeshRenderer>();
        Check(skins.Length>=2, "Ожидались два skinned mesh.");
        var ids = skins.SelectMany(s=>s.sharedMaterials)
            .Select(m=>Regex.Match(m.name,@"1\d{3}").Value).Distinct().ToArray();
        Debug.Log("Guard: tiles=" + string.Join(",",ids));
        Check(ids.Length>=3 && !ids.Contains(""), "Проверьте имена материалов Tile1001 и далее.");
        var tiles = ids.ToDictionary(id=>id,id=>Tile(id,shader));
        foreach (var s in skins)
        {
            s.sharedMaterials = s.sharedMaterials.Select(m=>tiles[Regex.Match(m.name,@"1\d{3}").Value]).ToArray();
            s.updateWhenOffscreen = true;
            Check(s.bones.Length>0, "Пустая привязка " + s.name);
        }
        var anim = hero.GetComponent<Animator>() ; if (!anim) anim=hero.AddComponent<Animator>();
        const string ctrlPath=Folder+"GuardIdle.controller";
        var ctrl=AssetDatabase.LoadAssetAtPath<AnimatorController>(ctrlPath);
        if (!ctrl) ctrl=AnimatorController.CreateAnimatorControllerAtPath(ctrlPath);
        if (ctrl.layers.Length==0) ctrl.AddLayer("Base Layer"); var sm=ctrl.layers[0].stateMachine;
        if (!sm.defaultState) sm.defaultState=sm.AddState("Idle");
        sm.defaultState.motion=clip;
        anim.runtimeAnimatorController=ctrl;
        anim.applyRootMotion=false;

        clip.SampleAnimation(hero,0);
        var major=skins.OrderByDescending(s=>s.sharedMesh.vertexCount).First();
        var points=Baked(major);
        var bounds=new Bounds(points[0],Vector3.zero);
        foreach (var v in points) bounds.Encapsulate(v);
        Debug.Log($"WORLD {major.bounds} scale {major.transform.lossyScale}"); float h=bounds.size.y;
        Debug.Log($"Guard: bounds={bounds}, vertices={points.Length}");
        Check(h>1.5f && h<2.8f, "Проверьте единицы FBX и вертикальную ось.");
        // Носки сапог выступают вперёд относительно оси скелета.
        var toes=points.Where(v=>v.y<bounds.min.y+h*.067f).ToArray();
        float front=Mathf.Sign(toes.Average(v=>v.z)-hero.transform.position.z);
        Debug.Log("Guard: front Z="+front);
        clip.SampleAnimation(hero,1.25f);
        var moved=Baked(major);
        float delta=points.Zip(moved,Vector3.Distance).Max();
        Check(delta>.001f, "Сетка не меняется в четверти цикла.");
        clip.SampleAnimation(hero,clip.length);
        float gap=points.Zip(Baked(major),Vector3.Distance).Max();
        Debug.Log($"Guard: motion={delta} m, seam={gap} m");
        Check(gap<.005f, "Граница цикла имеет скачок.");
        clip.SampleAnimation(hero,0);
        var ground=new GameObject("Ground",typeof(MeshFilter),typeof(MeshRenderer));
        ground.GetComponent<MeshFilter>().sharedMesh=Resources.GetBuiltinResource<Mesh>("Plane.fbx");
        ground.transform.position=Vector3.up*(bounds.min.y-.002f);
        var stone=Surface("Stone",Shader.Find("Standard"));
        stone.color=new Color(.18f,.222f,.28f);
        stone.SetFloat("_Glossiness",.21f);
        ground.GetComponent<Renderer>().sharedMaterial=stone;
        RenderSettings.ambientMode=AmbientMode.Flat;
        RenderSettings.ambientLight=new Color(.57f,.62f,.72f);
        Sun("Key",new Vector3(.65f,-.87f,-front),new Color(1,.87f,.73f),1.35f,true);
        Sun("Rim",new Vector3(-.6f,-.6f,front),new Color(.44f,.72f,1),2.1f);
        Sun("Fill",new Vector3(-1,-.15f,-front*.55f),new Color(.56f,.71f,1),.68f);
        var camera=new GameObject("Main Camera").AddComponent<Camera>();
        camera.tag="MainCamera";
        camera.clearFlags=CameraClearFlags.SolidColor;
        camera.backgroundColor=new Color(.06f,.095f,.15f);
        camera.fieldOfView=32;
        var center=new Vector3(bounds.center.x,bounds.center.y,0);
        camera.transform.position=center+new Vector3(.34f,.14f,2.1f*front)*h;
        camera.transform.LookAt(center);
        AssetDatabase.SaveAssets();
        Check(EditorSceneManager.SaveScene(scene,Scene),"Не удалось сохранить сцену.");
        EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(Scene,true)};
        clip.SampleAnimation(hero,1.25f);
        Capture(camera);
        Views(camera,bounds.center,h,front);
        clip.SampleAnimation(hero,0);
        InspectLoop(hero,clip,skins,camera);
        ActionScene(hero,camera,ground,front,tiles);
        Debug.Log($"GUARD_OK tiles={ids.Length} maps={ids.Length*7} skins={skins.Length}");
    }
}





