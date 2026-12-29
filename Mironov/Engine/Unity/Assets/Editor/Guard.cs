using System;
using System.IO;
using System.Linq;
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
            if (t.maxTextureSize != 8192 || t.npotScale!=TextureImporterNPOTScale.None || t.textureCompression!=TextureImporterCompression.Uncompressed || t.sRGBTexture != (channel=="BaseColor" || channel=="Emissive")) { t.textureType = channel == "Normal" ? TextureImporterType.NormalMap : TextureImporterType.Default;
            t.sRGBTexture = channel == "BaseColor" || channel == "Emissive";
            t.npotScale = TextureImporterNPOTScale.None;
            t.wrapMode = TextureWrapMode.Repeat;
            t.maxTextureSize = 8192;
            t.textureCompression = TextureImporterCompression.Uncompressed;
            t.SaveAndReimport(); }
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

    static void Capture(Camera camera)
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
            File.WriteAllBytes("Guard.png", image.EncodeToPNG());
            var pixels = image.GetPixels32();
            int pink = pixels.Count(x=>x.r>240 && x.g<20 && x.b>240);
            Check(pink < pixels.Length/100, "Ошибка шейдера при рендере.");
            Check(pixels.Any(x=>x.r>120 && x.r>x.b*1.1f), "Нет тёплых деталей в кадре.");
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
        clip.SampleAnimation(hero,0);
        Debug.Log($"GUARD_OK tiles={ids.Length} maps={ids.Length*7} skins={skins.Length}");
    }
}





