<?php

/**
 * Minimal stand-in for the S3 client the original site used, storing objects
 * as files: <root>/<bucket>/<key>. It implements only what the site calls:
 * putObject, getObject and doesObjectExist, with the same argument shapes.
 */
class LocalObjectStore {
    private $root;

    public function __construct($root) {
        $this->root = rtrim($root, '/');
    }

    private function path($bucket, $key) {
        $bucket = (string)$bucket;
        $key = (string)$key;
        // Keys are user IDs and replay/log file names; refuse anything path-like.
        if(!preg_match('/^[A-Za-z0-9_-]+$/', $bucket) || !preg_match('/^[A-Za-z0-9_.-]+$/', $key) || $key[0] == '.') {
            throw new Exception("Invalid storage key");
        }
        return $this->root.'/'.$bucket.'/'.$key;
    }

    public function putObject($args) {
        $path = $this->path($args['Bucket'], $args['Key']);
        $dir = dirname($path);
        if(!is_dir($dir) && !mkdir($dir, 0770, true) && !is_dir($dir)) {
            throw new Exception("Cannot create storage folder");
        }
        // Write then rename, so readers never see a half-written file.
        $tmp = $path.'.tmp'.getmypid();
        if(file_put_contents($tmp, $args['Body']) === false || !rename($tmp, $path)) {
            @unlink($tmp);
            throw new Exception("Cannot write object");
        }
        return array();
    }

    public function getObject($args) {
        $path = $this->path($args['Bucket'], $args['Key']);
        if(!is_file($path)) throw new Exception("No such object");
        return array('Body' => file_get_contents($path));
    }

    public function doesObjectExist($bucket, $key) {
        try {
            return is_file($this->path($bucket, $key));
        } catch (Exception $e) {
            return false;
        }
    }
}
