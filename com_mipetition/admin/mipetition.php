<?php
\defined('_JEXEC') or die;

use Joomla\CMS\Factory;

$app        = Factory::getApplication();
$dispatcher = $app->bootComponent('com_mipetition');
$dispatcher->dispatch();
