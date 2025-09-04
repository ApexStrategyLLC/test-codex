<?php
/**
 * @package     Joomla.Administrator
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Administrator\Controller;

\defined('_JEXEC') or die;

use Joomla\CMS\MVC\Controller\AdminController;

/**
 * Controller for list of recipients.
 */
class RecipientsController extends AdminController
{
    /**
     * Proxy for getModel.
     *
     * @param   string  $name    Model name.
     * @param   string  $prefix  Class prefix.
     * @param   array   $config  Configuration array.
     *
     * @return \Joomla\CMS\MVC\Model\BaseDatabaseModel
     */
    public function getModel($name = 'Recipient', $prefix = 'Administrator', $config = [])
    {
        return parent::getModel($name, $prefix, ['ignore_request' => true]);
    }
}
